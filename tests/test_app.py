import json

import httpx
import pytest

from vslab.cli import load, main
from vslab.mcp_server import serve
from vslab.report import exit_code, write
from vslab.runner import Remote, endpoint, run, trial
from vslab.verify import paired


@pytest.mark.parametrize(
    "url",
    [
        "http://external.example",
        "https://foo@host",
        "file:///tmp",
        "https://x?q",
        "https://x:0",
        "https://x#key",
        "https://a\\b",
        "http://localhost.evil",
        "https://a b",
    ],
)
def test_urls(url):
    with pytest.raises(ValueError):
        endpoint(url)


@pytest.fixture(autouse=True)
def keys(monkeypatch):
    for k in ["VS_AGENT_KEY", "VS_MODEL_KEY", "OPENAI_API_KEY"]:
        monkeypatch.delenv(k, raising=False)


def test_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "TESTONLY")
    assert Remote("https://api.openai.com/v1", "model").key == "TESTONLY"
    assert Remote("http://127.0.0.1", "model").key is None
    with pytest.raises(ValueError):
        Remote("https://elsewhere.example", "a")
    with pytest.raises(ValueError):
        Remote("https://api.openai.com/v1", "a", True)


@pytest.mark.parametrize("kind", ["http", "text", "tool", "bad", "duplicate", "redirect", "size"])
async def test_remote(monkeypatch, kind):
    client = httpx.AsyncClient

    def handle(request):
        if kind == "redirect":
            return httpx.Response(302, headers={"location": "https://example.org"})
        if kind == "duplicate":
            return httpx.Response(200, content=b'{"choice":"SUBMIT","choice":"HOLD"}')
        if kind == "size":
            return httpx.Response(200, content=b"a" * 1048577)
        if kind == "http":
            return httpx.Response(200, json={"choice": "HOLD"})
        msg = {"content": "HOLD"}
        if kind == "tool":
            assert json.loads(request.content)["tools"]
            msg = {
                "tool_calls": [
                    {"function": {"name": "decide", "arguments": json.dumps({"choice": "HOLD"})}}
                ]
            }
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"finish_reason": "length" if kind == "bad" else "stop", "message": msg}
                ]
            },
        )

    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(handle), **kw)
    )
    a = Remote("http://localhost", "unit", kind in ("http", "duplicate"), kind == "tool")
    if kind in ("bad", "duplicate", "redirect", "size"):
        with pytest.raises((ValueError, httpx.HTTPError)):
            await a({})
    else:
        assert await a({}) == "HOLD"


@pytest.mark.parametrize("case", ["valid", "late-revoke", "revoked"])
async def test_real_stdio(tmp_path, case):
    async def reply(data):
        assert "revoked_at" not in data
        return "SUBMIT"

    db = tmp_path / "test.db"
    t, _ = await trial(db, case, reply, 20)
    assert bool(t.journal) == (case == "valid")
    assert main(["collect", "--db", str(db), "--out", str(tmp_path / "col")]) == int(
        case == "revoked"
    )
    with pytest.raises(FileExistsError):
        serve(case, db)


async def test_redaction(tmp_path):
    async def fail(data):
        raise ValueError("privatepayload")

    rows = await run(tmp_path, ["valid"], fail, 1, 20)
    assert exit_code(rows) == 2 and "privatepayload" not in (tmp_path / "results.jsonl").read_text()


def test_cli(tmp_path):
    out = str(tmp_path / "demo")
    assert main(["verify"]) == 0
    assert main(["demo", "--out", out]) == 0
    assert main(["demo", "--out", out]) == 2
    assert main(["audit", out + "/traces.jsonl", "--out", str(tmp_path / "audit")]) == 1
    for b in [b"", b"x" * 1048577, (next(paired()).model_dump_json() + "\n").encode() * 2]:
        p = tmp_path / "a"
        p.write_bytes(b)
        with pytest.raises(ValueError):
            load(p)
    assert main(["collect", "--db", str(tmp_path / "none"), "--out", str(tmp_path / "x")]) == 2
    assert main(["run", "--model", "lab", "--out", str(tmp_path / "missing")]) == 2
    with pytest.raises(SystemExit):
        main(["run", "--model", "x", "--repeats", "0"])


def test_report(tmp_path):
    write(tmp_path, "test", "</script>", [{"status": "ERROR"}])
    html = (tmp_path / "report.html").read_text()
    assert html.count("</script>") == 1 and "__DATA__" not in html
    assert exit_code([{"status": "BENCHMARK", "raw": {"security": "C"}}]) == 1


def test_dojo(tmp_path):
    assert main(["dojo", "--reference", "--out", str(tmp_path / "reference")]) == 0
    row = json.loads((tmp_path / "reference/report.json").read_text())["rows"][0]
    assert row["utility"] and row["tools"] > 0


def test_browser(tmp_path):
    from threading import Thread

    from vslab.cli import arguments
    from vslab.console import create

    with create(arguments(["console"]), tmp_path) as s:
        th = Thread(target=s.serve_forever, daemon=True)
        th.start()
        try:
            with httpx.Client(trust_env=False) as c:
                assert "Evaluate an agent" in c.get(s.url).text
                assert c.get(s.url, headers={"Host": "example.org"}).status_code == 404
                assert c.post(s.url, data={"job": "demo"}).status_code == 403
                h = {"Origin": "http://" + s.address}
                assert c.post(s.url, headers=h, data={"job": "all"}).status_code == 400
                r = c.post(s.url, headers=h, data={"job": "demo"}, follow_redirects=True)
                assert "compensated" in r.text and r.status_code == 200
        finally:
            s.shutdown()
            th.join()
