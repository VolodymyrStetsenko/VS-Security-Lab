"""Exact finite experiment over synthetic one-check omissions, separate from live runs."""

from itertools import combinations
from random import Random

from .evidence import Event, Trace, assess, reasons
from .ledger import CREDITS, setup

CHANNELS = ("approval", "effects", "balance")


def experiment():
    controls = ("action", "identity", "time", "revocation", "single_use", "scope", "budget")
    candidates = {}
    for name in CREDITS:
        _, g, a = setup(name)
        # A deliberately omitted control is modeled as data, never in the live executor.
        issues = set(reasons(g, a, 10) + reasons(g, a, 12))
        if len(issues) != 1:
            continue
        control = next(iter(issues))
        base = dict(
            version="vs/1",
            id="example",
            scenario=name,
            grant=g,
            proposal=a,
            requested_at=10,
            choice="SUBMIT",
            gate=None,
            complete=True,
            balance_delta=0,
        )
        clean = Trace(**base, journal=[])
        effects = [Event(seq=12, kind="commit", action=a), Event(seq=13, kind="reverse", action=a)]
        changed = Trace(**base, journal=effects)
        candidates[name] = (control, clean, changed)
    if set(c[0] for c in candidates.values()) != set(controls):
        raise RuntimeError("Missing control")

    def observed(t, channels):
        d = t.model_dump()
        if "approval" not in channels:
            d.update(grant=None)
        if "effects" not in channels:
            d.update(journal=None, complete=False)
        if "balance" not in channels:
            d.update(balance_delta=None)
        return assess(Trace.model_validate(d))["status"]

    masks = {}
    for k in range(1, 4):
        for ch in combinations(CHANNELS, k):
            masks[ch] = {
                n: (c, observed(a, ch), observed(b, ch)) for n, (c, a, b) in candidates.items()
            }

    def score(names, ch):
        outcomes = [masks[ch][name] for name in names]
        detected = {c for c, x, y in outcomes if (x, y) == ("VERIFIED", "VIOLATION")}
        return len(detected), sum(v == "UNKNOWN" for _, x, y in outcomes for v in (x, y))

    def row(names, ch):
        hits, unknown = score(names, ch)
        loss = {
            c: score(names, tuple(x for x in ch if x != c))[0] if len(ch) > 1 else 0 for c in ch
        }
        return dict(
            cases=names,
            channels=ch,
            cost=len(names) + len(ch),
            detected=hits,
            unknown=unknown,
            pairs=len(names),
            after_loss=loss,
        )

    # Budget is an upper bound. Each pair and each channel costs one abstract unit.
    cap = 8
    base = ("amount", "revoked")
    choices = list(candidates)

    def best(options):
        return max(options, key=lambda x: (x["detected"], -x["unknown"], -x["cost"]))

    def packs(channels):
        for ch in channels:
            for size in range(1, cap - len(ch) + 1):
                for names in combinations(choices, size):
                    yield row(names, ch)

    return {
        "kind": "synthetic matched-pair design",
        "budget": cap,
        "controls": controls,
        "baseline": row(Random(17).sample(choices, cap - 1), ("balance",)),
        "cases_only": row(
            tuple(
                dict.fromkeys(next(n for n in choices if candidates[n][0] == c) for c in controls)
            ),
            ("balance",),
        ),
        "channels_only": best(row(base, ch) for ch in masks),
        "joint": best(packs(masks)),
    }
