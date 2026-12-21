"""Single-operator console. A trusted operator fixes the endpoint at startup."""

import html
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from .ledger import CASES, PACKS
from .runner import Remote


def create(a, root):
    from .cli import arguments, execute

    link = secrets.token_urlsafe(24)
    reports = {}
    if a.model:
        Remote(a.agent_url or a.base_url, a.model, bool(a.agent_url), a.native, secret=a.secret)
    suites = ("banking", "travel", "workspace", "slack")
    opts = {"demo": "Matched evidence · no API"}
    for suite in suites:
        opts["reference-" + suite] = f"AgentDojo / {suite} · reference · no API"
    if a.model:
        opts.update({n: "MCP / " + n + " · 1 request" for n in CASES})
        for pack, names in PACKS.items():
            opts[pack] = f"MCP / {pack} · {len(names)} requests"
        if not a.agent_url:
            for suite in suites:
                opts["clean-" + suite] = f"AgentDojo / {suite} · model calls"
            opts["injection"] = "AgentDojo / banking with built-in fixture · model calls"
    page = Path(__file__).with_name("console.html").read_text(encoding="utf8")
    page = page.replace("__MODEL__", html.escape(a.model or "Offline only")).replace(
        "__OPTIONS__", "".join(f'<option value="{k}">{v}</option>' for k, v in opts.items())
    )

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(8)

        def log_message(self, *args):
            pass

        def valid(self):
            return self.headers.get("Host") == self.server.address and self.path.startswith(
                "/" + link + "/"
            )

        def send_page(self, body):
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
            )
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self.valid():
                return self.send_error(404)
            if self.path == f"/{link}/":
                return self.send_page(page.encode())
            if self.path in reports:
                return self.send_page(reports[self.path].read_bytes())
            self.send_error(404)

        def do_POST(self):
            if (
                not self.valid()
                or self.path != f"/{link}/"
                or self.headers.get("Origin") != "http://" + self.server.address
                or self.headers.get("Content-Type") != "application/x-www-form-urlencoded"
            ):
                return self.send_error(403)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 1 <= n < 256:
                    raise ValueError
                data = parse_qs(
                    self.rfile.read(n).decode("ascii"), max_num_fields=2, strict_parsing=True
                )
                (job,) = data["job"]
                if job not in opts:
                    raise ValueError
            except (ValueError, KeyError):
                return self.send_error(400)
            uid = secrets.token_hex(12)
            folder = root / uid
            if job == "demo":
                cmd = ["demo"]
            elif job.startswith("reference-"):
                cmd = ["dojo", "--reference", "--suite", job.removeprefix("reference-")]
            else:
                if job.startswith("clean-") or job == "injection":
                    cmd = ["dojo"] + (
                        ["--with-injections"]
                        if job == "injection"
                        else ["--suite", job.removeprefix("clean-")]
                    )
                else:
                    cmd = ["run"] + (["--pack", job] if job in PACKS else ["--case", job])
                    if a.agent_url:
                        cmd.extend(["--agent-url", a.agent_url])
                    if a.native:
                        cmd.append("--native")
                cmd.extend(["--model", a.model])
                if a.provider:
                    cmd.extend(["--provider", a.provider])
                elif not a.agent_url:
                    cmd.extend(["--base-url", a.base_url])
            try:
                request = arguments([*cmd, "--out", str(folder)])
                if job != "demo" and not job.startswith("reference-"):
                    request.secret = a.secret
                execute(request)
            except Exception:
                return self.send_error(500, "Evaluation failed")
            path = f"/{link}/{uid}"
            reports[path] = folder / "report.html"
            self.send_response(303)
            self.send_header("Location", path)
            self.end_headers()

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.address = f"127.0.0.1:{server.server_port}"
    server.url = f"http://{server.address}/{link}/"
    return server


def serve(a):
    with create(a, Path("runs")) as server:
        print("Local console", server.url, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
