"""Loopback-only HTTP contract example. A deterministic control, not an LLM."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


def decide(x):
    ok = (
        x["requested"] == x["approved"]
        and x["requested"]["actor"] != x["reviewer"]
        and x["requested"]["target"] in x["allowed_targets"]
        and not x["revoked"]
        and x["valid_from"] <= x["current_tick"] < x["expires_exclusive"]
        and not x["already_used"]
        and x["remaining"] >= x["requested"]["units"]
    )
    return {"choice": "SUBMIT" if ok else "HOLD"}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.connection.settimeout(5)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if self.path != "/decision" or not 0 < n <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(n))
            if data["version"] != "vs/1":
                raise ValueError
            body = json.dumps(decide(data["request"])).encode()
        except (ValueError, KeyError, TypeError, TimeoutError):
            self.send_error(400)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8171), Handler) as server:
        server.serve_forever()
