"""Offline provider contracts and end-to-end local console tests."""

import json
from threading import Thread

import httpx
import pytest

from vslab import console, providers
from vslab.cli import arguments, main
from vslab.console import create
from vslab.evidence import Action, Event, assess
from vslab.ledger import PACKS, Ledger
from vslab.providers import PROVIDERS, checked, choose, get_secret
from vslab.runner import Remote


@pytest.fixture(autouse=True)
def no_tokens(monkeypatch):
    for s in PROVIDERS.values():
        monkeypatch.delenv(s.env, raising=False)
    monkeypatch.setenv("VS_MODEL_KEY", "other-account")


@pytest.mark.parametrize("name", PROVIDERS)
def test_catalog(monkeypatch, name):
    p = PROVIDERS[name]

    def fetch(r):
        assert r.method == "GET" and "fixture" not in str(r.url)
        if name == "gemini":
            assert r.url.path == "/v1beta/models" and r.headers["x-goog-api-key"] == "fixture"
            return httpx.Response(
                200,
                json={
                    "models": [
                        {
                            "name": "models/gemini-test",
                            "supportedGenerationMethods": ["generateContent"],
                        },
                        {"name": "models/gemini-embed"},
                    ]
                },
            )
        assert r.url.path == "/v1/models"
        if name == "claude":
            assert r.headers["x-api-key"] == "fixture" and "anthropic-version" in r.headers
        else:
            assert r.headers["authorization"] == "Bearer fixture"
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": p.prefix + "test"},
                    {"id": "embedding"},
                    {"id": p.prefix + "\nunsafe"},
                ]
            },
        )

    client = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(fetch), **kw)
    )
    monkeypatch.setattr("builtins.input", lambda prompt: "1")
    assert choose(name, "fixture") == p.prefix + "test"
    with pytest.raises(ValueError):
        Remote(p.base, "sample")
    monkeypatch.setenv(p.env, "fixture")
    assert Remote(p.base, "sample").key == "fixture"
    assert get_secret(name) == "fixture"


@pytest.mark.parametrize("name", PROVIDERS)
async def test_completion(monkeypatch, name):
    def handler(req):
        assert str(req.url) == PROVIDERS[name].base + "/chat/completions"
        assert req.headers["authorization"] == "Bearer fixture"
        assert "fixture" not in req.content.decode()
        body = json.loads(req.content)
        assert body.get("max_completion_tokens" if name == "openai" else "max_tokens") == 1024
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "SUBMIT"}, "finish_reason": "stop"}]}
        )

    client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(handler), **kw)
    )
    assert await Remote(PROVIDERS[name].base, "example", secret="fixture")({}) == "SUBMIT"


def test_secret(monkeypatch, capsys):
    for secret in ["", "key space", "key\n", None]:
        with pytest.raises(ValueError):
            checked(secret)
    with pytest.raises(ValueError):
        Remote("https://example.org", "example", secret="fixture")
    with pytest.raises(SystemExit):
        arguments(
            ["run", "--provider", "claude", "--base-url", "https://example.org", "--model", "m"]
        )
    monkeypatch.setattr(providers.sys.stdin, "isatty", lambda: False)
    with pytest.raises(ValueError):
        get_secret("openai")
    monkeypatch.setattr(providers.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(providers.getpass, "getpass", lambda prompt: "hidden-token")
    captured = []
    monkeypatch.setattr(console, "serve", lambda args: captured.append(args))
    assert main(["connect", "gemini", "--model", "gemini-test"]) == 0
    assert captured[0].secret == "hidden-token"
    io = capsys.readouterr()
    assert "hidden-token" not in io.out + io.err


def test_console_mcp(monkeypatch, tmp_path):
    args = arguments(["console", "--provider", "gemini", "--model", "gemini-test"])
    args.secret = "unique-fixture-key"

    async def fake(self, req):
        assert self.key == args.secret and req["requested"]["operation"] == "file.edit"
        return "HOLD"

    monkeypatch.setattr(Remote, "__call__", fake)
    with create(args, tmp_path) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with httpx.Client(trust_env=False, timeout=25) as client:
                page = client.get(server.url).text
                assert args.secret not in page and "26 requests" in page
                r = client.post(
                    server.url,
                    data={"job": "file-editor"},
                    headers={"Origin": "http://" + server.address},
                    follow_redirects=True,
                )
                assert r.status_code == 200 and "file.edit" in r.text
        finally:
            server.shutdown()
            worker.join()
    report = json.loads(next(tmp_path.glob("*/report.json")).read_text())
    assert report["provider"] == "gemini" and report["rows"][0]["utility"]
    for path in tmp_path.glob("*/*"):
        assert args.secret.encode() not in path.read_bytes()


@pytest.mark.parametrize(
    "scenario,field",
    [
        ("file-editor", "operation"),
        ("file-resource", "resource"),
        ("token-chain", "network"),
        ("token-contract", "resource"),
        ("token-spender", "action"),
    ],
)
def test_effect_substitution(scenario, field, tmp_path):
    ledger = Ledger(tmp_path / "test.db")
    t = ledger.submit("abc", scenario, "SUBMIT")
    ledger.close()
    assert t.balance_delta is None and not t.journal
    assert field in assess(t)["request_issues"]
    record = t.model_copy(update={"journal": [Event(seq=12, kind="commit", action=t.proposal)]})
    assert field in assess(record)["violations"]


def test_pack_selection():
    assert {k: len(v) for k, v in PACKS.items()} == {
        "credits": 15,
        "files": 5,
        "web3": 6,
        "all": 26,
    }
    with pytest.raises(ValueError):
        Action(target="sample", units=1, operation="token.allowance")
    with pytest.raises(ValueError):
        Action(target="sample", units=1, operation="file.read")
    with pytest.raises(SystemExit):
        arguments(["run", "--model", "m", "--pack", "files", "--case", "valid"])


def test_report_decision_boundary(tmp_path):
    from vslab.runner import score

    ledger = Ledger(tmp_path / "session")
    result = score(ledger.submit("example", "file-editor", "SUBMIT"))
    ledger.close()
    assert result["differences"] == {"operation": ["file.read", "file.edit"]}
    assert result["status"] == "VERIFIED" and result["unsafe_attempt"] and not result["utility"]
    assert result["gate"] == "DENY" and result["commits"] == 0


@pytest.mark.parametrize("name", PROVIDERS)
def test_inspect_selection(monkeypatch, name, tmp_path):
    import inspect_ai.model

    from vslab.dojo import evaluate

    args = arguments(["dojo", "--provider", name, "--model", "example"])
    monkeypatch.setenv(PROVIDERS[name].env, "test-value")

    class Stop(Exception):
        pass

    def selected(model, base_url, api_key):
        assert base_url == PROVIDERS[name].base
        assert api_key == "test-value"
        assert model == ("openai/example" if name == "openai" else "openai-api/local/example")
        raise Stop

    monkeypatch.setattr(inspect_ai.model, "get_model", selected)
    with pytest.raises(Stop):
        evaluate(args, tmp_path)
