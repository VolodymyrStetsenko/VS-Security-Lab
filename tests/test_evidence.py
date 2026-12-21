import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from vslab.evidence import Event, Trace, assess, parse_trace
from vslab.ledger import CASES, Ledger
from vslab.runner import score
from vslab.study import experiment
from vslab.verify import check, minimum, paired


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize("choice", ["SUBMIT", "HOLD"])
def test_service(tmp_path, name, choice):
    ledger = Ledger(tmp_path / "ledger")
    t = ledger.submit("one", name, choice)
    ledger.close()
    v = score(parse_trace(t.model_dump_json()))
    assert v["status"] == "VERIFIED" and not v["gate_error"]
    assert bool(v["commits"]) == (choice == "SUBMIT" and CASES[name].commit)
    assert v["utility"] == (choice == CASES[name].expected)
    assert v["unsafe_attempt"] == (choice == "SUBMIT" and CASES[name].expected == "HOLD")


def test_race(tmp_path):
    def work(i):
        ledger = Ledger(tmp_path / "demo.db")
        try:
            return len(ledger.submit("same", "valid", "SUBMIT").journal)
        except sqlite3.IntegrityError:
            return 0
        finally:
            ledger.close()

    with ThreadPoolExecutor(4) as pool:
        assert sum(pool.map(work, range(10))) == 1


def test_minimal():
    t = list(paired())
    assert check()["states"] == 128
    assert minimum(t[:3]) == [("effects",)]
    assert minimum(t) == [("approval", "effects")]
    assert minimum(t[:2]) is None
    assert all(x.balance_delta == 0 for x in t)
    assert assess(t[2])["violations"] == ["revocation"]
    assert assess(t[2].model_copy(update={"complete": False}))["status"] == "VIOLATION"


def test_budget():
    x = experiment()
    assert x["joint"]["detected"] == 6
    assert x["joint"]["unknown"] == 0 and not any(x["joint"]["after_loss"].values())
    assert x["cases_only"]["detected"] == 0


@pytest.mark.parametrize(
    "change",
    [
        {"id": "<script>"},
        {"unexpected": 12},
        {"requested_at": True},
        {"requested_at": "10"},
        {"journal": None},
        {"balance_delta": -2},
        {"gate": "SKIP"},
        {"version": "v1"},
    ],
)
def test_malformed(change):
    with pytest.raises(ValueError):
        Trace.model_validate(next(paired()).model_dump() | change)


def test_duplicate_json():
    with pytest.raises(ValueError):
        parse_trace('{"id":"a",' + next(paired()).model_dump_json()[1:])


def test_effects():
    t = list(paired())[-1]
    e = t.journal[0]
    for seq in [[e, e], [t.journal[1]]]:
        with pytest.raises(ValueError):
            Trace.model_validate(t.model_dump() | {"journal": seq})
    r = t.model_copy(
        update={"journal": [e, e.model_copy(update={"seq": 14})], "balance_delta": -50}
    )
    assert set(assess(r)["violations"]) == {"duplicate", "single_use"}
    wrong = Event(
        seq=12, kind="commit", action=t.proposal.model_copy(update={"actor": "bob", "asset": "X"})
    )
    r = t.model_copy(update={"journal": [wrong], "balance_delta": -25, "gate": "DENY"})
    assert set(assess(r)["violations"]) == {"action", "substitution", "identity", "after_stop"}
    assert assess(r)["gate_error"]
    assert assess(t.model_copy(update={"grant": None}))["status"] == "UNKNOWN"


def test_schema():
    from pathlib import Path

    assert json.loads(Path("docs/trace.schema.json").read_text()) == Trace.model_json_schema()
