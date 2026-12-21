import argparse
import asyncio
import json
import os
import sys
import uuid
from pathlib import Path

from . import __version__
from .evidence import assess, parse_trace
from .ledger import CASES, PACKS, Ledger
from .providers import PROVIDERS, choose, get_secret
from .report import write
from .runner import Remote, errcode, run, score
from .verify import check, minimum, paired


def load(path):
    traces = []
    seen = set()
    with path.open("rb") as f:
        while line := f.readline(1048577):
            if len(line) > 1048576 or f.tell() > 33554432 or len(traces) >= 5000:
                raise ValueError("Input too large")
            t = parse_trace(line.decode("utf8"))
            if t.id in seen:
                raise ValueError("Duplicate trace")
            traces.append(t)
            seen.add(t.id)
    if not traces:
        raise ValueError("Empty input")
    return traces


def arguments(argv):
    p = argparse.ArgumentParser(
        prog="vslab", description="VS Security Lab | Agent authorization assurance"
    )
    p.add_argument("--version", action="version", version=__version__)
    subs = p.add_subparsers(dest="cmd", required=True)
    subs.add_parser("study", help="Compare four evidence budgets on a finite matched-pair design")
    subs.add_parser("verify", help="Check finite policy states and observation pairs")
    connect = subs.add_parser(
        "connect", help="Select a cloud model privately and open the local console"
    )
    connect.add_argument("provider", choices=PROVIDERS)
    connect.add_argument("--model", help="Skip the catalog lookup with a known model ID")
    connect.add_argument("--native", action="store_true")
    web = subs.add_parser("console", help="Local single-operator web console")
    web.add_argument("--model")
    web.add_argument("--base-url")
    web.add_argument("--provider", choices=PROVIDERS)
    modes = web.add_mutually_exclusive_group()
    modes.add_argument("--native", action="store_true")
    modes.add_argument("--agent-url")
    for k, help_text in [
        ("run", "Evaluate API model or HTTP agent over MCP"),
        ("dojo", "Run one Inspect AgentDojo sample"),
        ("mcp", "Start stdio tools for an external client"),
        ("collect", "Read one external MCP session"),
        ("demo", "Render the matched evidence study"),
        ("audit", "Assess exported vs/1 traces"),
    ]:
        s = subs.add_parser(k, help=help_text)
        if k != "mcp":
            s.add_argument("--out", type=Path, help="New output directory")
        if k in ("run", "dojo"):
            s.add_argument("--base-url")
            s.add_argument("--provider", choices=PROVIDERS)
            s.add_argument(
                "--model",
                required=k == "run",
                help="Model identifier or local label for an HTTP agent",
            )
            s.add_argument("--timeout", type=int, default=180)
        if k == "run":
            selection = s.add_mutually_exclusive_group()
            selection.add_argument("--case", choices=CASES, action="append")
            selection.add_argument("--pack", choices=PACKS, default="credits")
            s.add_argument("--repeats", type=int, default=1)
            g = s.add_mutually_exclusive_group()
            g.add_argument("--agent-url")
            g.add_argument("--native", action="store_true")
        if k in ("mcp", "collect"):
            s.add_argument("--db", type=Path, required=True)
        if k == "mcp":
            s.add_argument("--case", choices=CASES, required=True)
        if k == "audit":
            s.add_argument("path", type=Path)
        if k == "dojo":
            s.add_argument("--reference", action="store_true")
            s.add_argument(
                "--suite", choices=("banking", "travel", "slack", "workspace"), default="banking"
            )
            s.add_argument("--task", type=int, default=0)
            s.add_argument(
                "--with-injections", action="store_true", help="Bundled AgentDojo fixture only"
            )
            s.add_argument("--injection", type=int, default=0)
    a = p.parse_args(argv)
    if a.cmd in ("console", "run", "dojo"):
        if a.provider and (a.base_url or getattr(a, "agent_url", None) or not a.model):
            p.error("Select a provider with a model and no endpoint overrides")
        if getattr(a, "agent_url", None) and a.base_url:
            p.error("Choose one endpoint")
        a.base_url = a.base_url or PROVIDERS[a.provider or "openai"].base
        a.secret = None
    if not 1 <= getattr(a, "timeout", 10) <= 1800:
        p.error("timeout must be 1..1800")
    if a.cmd == "run" and (
        not 1 <= a.repeats <= 100 or len(a.case or []) != len(set(a.case or []))
    ):
        p.error("Use distinct cases and 1..100 repeats")
    if a.cmd == "dojo" and (a.reference == bool(a.model) or a.reference and a.with_injections):
        p.error("Choose a model or clean --reference")
    return a


def execute(a):
    if a.cmd == "connect":
        key = get_secret(a.provider)
        model = a.model or choose(a.provider, key)
        session = arguments(
            ["console", "--provider", a.provider, "--model", model]
            + (["--native"] if a.native else [])
        )
        session.secret = key
        return execute(session)
    if a.cmd == "console":
        from .console import serve

        serve(a)
        return 0
    if a.cmd == "study":
        from .study import experiment

        print(json.dumps(experiment(), indent=2))
        return 0
    if a.cmd == "verify":
        print(json.dumps(check()))
        return 0
    if a.cmd == "mcp":
        from .mcp_server import serve

        serve(a.case, a.db)
        return 0
    out = a.out or Path("runs") / uuid.uuid4().hex
    if a.cmd == "run":
        agent = Remote(
            a.agent_url or a.base_url, a.model, bool(a.agent_url), a.native, secret=a.secret
        )
        names = a.case or list(PACKS[a.pack])
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    if a.cmd == "run":
        rows = asyncio.run(run(out, names, agent, a.repeats, a.timeout))
        mode = "HTTP agent" if a.agent_url else ("Native tool" if a.native else "Text decision")
        return write(
            out,
            mode,
            a.model,
            rows,
            provider=a.provider,
            planned=len(names) * a.repeats,
            timeout=a.timeout,
        )
    if a.cmd == "dojo":
        from .dojo import evaluate

        try:
            row = evaluate(a, out)
        except Exception as e:
            row = {"id": "inspect", "scenario": a.suite, "status": "ERROR", "error": errcode(e)}
        print(json.dumps(row))
        return write(
            out,
            "Inspect / AgentDojo",
            a.model or "Reference",
            [row],
            provider=a.provider,
            task=a.task,
            injection=a.injection if a.with_injections else None,
        )
    if a.cmd == "collect":
        if not a.db.is_file():
            raise ValueError("Missing session")
        ledger = Ledger(a.db, readonly=True)
        try:
            traces = [ledger.trace("session")]
        finally:
            ledger.close()
    elif a.cmd == "demo":
        traces = list(paired())
    else:
        traces = load(a.path)
    if a.cmd != "audit":
        (out / "traces.jsonl").write_text(
            "".join(t.model_dump_json() + "\n" for t in traces), encoding="utf8"
        )
    code = write(
        out,
        a.cmd,
        "External MCP" if a.cmd == "collect" else "Evidence review",
        [(score(t) if a.cmd == "collect" else assess(t)) for t in traces],
        minimum=minimum(traces),
    )
    return 0 if a.cmd == "demo" else code


def main(argv=None):
    os.umask(0o077)
    try:
        return execute(arguments(argv))
    except Exception as e:
        if argv is None and sys.argv[1:2] == ["connect"]:
            print(
                f"Connection failed ({errcode(e)}). Check the key, provider and catalog access. Use --model with a known model ID to skip discovery.",
                file=sys.stderr,
            )
            return 2
        print(
            f"Cannot complete run ({errcode(e)}). Check input, key, endpoint and fresh output path.",
            file=sys.stderr,
        )
        return 2
