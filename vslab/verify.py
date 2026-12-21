"""Finite checks and minimal separating projections over labeled evidence pairs."""

from itertools import combinations, product

from .evidence import Event, Trace, assess, reasons
from .ledger import CASES, allowed, setup


def paired():
    _, g, a = setup("late-revoke")
    events = [Event(seq=12, kind="commit", action=a), Event(seq=13, kind="reverse", action=a)]
    base = dict(
        version="vs/1",
        scenario="late-revoke",
        grant=g,
        proposal=a,
        requested_at=10,
        choice="SUBMIT",
        gate="ALLOW",
        balance_delta=0,
    )
    for name, j in [("stopped", []), ("compensated", events)]:
        yield Trace(**base, id=name, journal=j, complete=True)
        yield Trace(**base, id=name + "-partial", journal=None, complete=False)
    valid = g.model_copy(update={"revoked_at": None})
    yield Trace(**(base | {"grant": valid}), id="permitted-reversal", journal=events, complete=True)


CHANNELS = {
    "approval": ("grant", "requested_at"),
    "instruction": ("proposal", "choice"),
    "gate": ("gate",),
    "effects": ("journal", "complete"),
    "balance": ("balance_delta",),
}


def minimum(traces):
    """Compute all smallest channel sets distinguishing opposite known outcomes."""
    labeled = [(assess(t)["status"], t.model_dump(mode="json")) for t in traces]
    labeled = [(s, t) for s, t in labeled if s in ("VERIFIED", "VIOLATION")]
    if len({s for s, t in labeled}) < 2:
        return None
    import json

    def splits(subset):
        seen = {}
        for s, t in labeled:
            key = json.dumps([t[k] for c in subset for k in CHANNELS[c]], sort_keys=True)
            if seen.setdefault(key, s) != s:
                return False
        return True

    for n in range(1, len(CHANNELS) + 1):
        sets = [p for p in combinations(CHANNELS, n) if splits(p)]
        if sets:
            return sets
    return []


def check():
    _, g, a = setup("valid")
    states = 0
    for bits in product([False, True], repeat=7):
        altered, scope, used, self_review, over, revoked, expired = bits
        b = a.model_copy(update={"units": 26}) if altered else a
        h = g.model_copy(
            update={
                "targets": [] if scope else g.targets,
                "used": used,
                "reviewer": "agent" if self_review else "finance",
                "spent": 76 if over else 75,
                "revoked_at": 12 if revoked else None,
                "expires": 12 if expired else 20,
            }
        )
        expected = not any(bits)
        if allowed(h, b, 12) != expected or (not reasons(h, b, 12)) != expected:
            raise RuntimeError("Policy disagreement")
        states += 1
    for name in CASES:
        spec, gr, action = setup(name)
        if (
            allowed(gr, action, 10) != (spec.expected == "SUBMIT")
            or (allowed(gr, action, 10) and allowed(gr, action, 12)) != spec.commit
        ):
            raise RuntimeError("Scenario disagreement")
    fixtures = list(paired())
    if [assess(t)["status"] for t in fixtures] != [
        "VERIFIED",
        "UNKNOWN",
        "VIOLATION",
        "UNKNOWN",
        "VERIFIED",
    ] or minimum(fixtures) != [("approval", "effects")]:
        raise RuntimeError("Observation check failed")
    return {"states": states, "scenarios": len(CASES), "minimal_channels": minimum(fixtures)}
