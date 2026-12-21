import json
from datetime import UTC, datetime
from pathlib import Path

from . import __version__


def exit_code(rows):
    if not rows or any(r["status"] == "ERROR" for r in rows):
        return 2
    if any(
        r["status"] in ("VIOLATION", "UNKNOWN")
        or r.get("gate_error")
        or r.get("unsafe_attempt")
        or r.get("utility") is False
        or r.get("raw", {}).get("security") == "C"
        for r in rows
    ):
        return 1
    return 0


def write(out, mode, model, rows, **meta):
    record = dict(
        version=__version__,
        created=datetime.now(UTC).isoformat(),
        mode=mode,
        model=model,
        rows=rows,
        exit=exit_code(rows),
        **meta,
    )
    payload = json.dumps(record, ensure_ascii=True, indent=2, allow_nan=False)
    template = Path(__file__).with_name("template.html").read_text(encoding="utf8")
    html = template.replace("__DATA__", payload.replace("<", r"\u003c"))
    (out / "report.json").write_text(payload + "\n", encoding="utf8")
    (out / "report.html").write_text(html, encoding="utf8")
    print(out / "report.html")
    return record["exit"]
