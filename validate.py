#!/usr/bin/env python3
"""validate.py - the course repo's standing proof.

Runs offline on the standard library alone. Every check prints one line;
the run ends with OVERALL PASS only when every check passed. DEMO lessons
add their checks here as they are built, so the count grows lesson by
lesson and the closing HEAD must still read OVERALL PASS from a fresh
clone.
"""
import sys

import promptcommon as pc

CHECKS = 0
FAILURES = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global CHECKS, FAILURES
    CHECKS += 1
    if not ok:
        FAILURES += 1
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


def main() -> int:
    # --- the frozen case set -------------------------------------------
    check("case set size", len(pc.CASES) == 96, f"{len(pc.CASES)} cases")
    check("eight intents", sorted({c['intent'] for c in pc.CASES}) == sorted(pc.INTENTS))
    check("golden/held-back split", len(pc.GOLDEN) == 64 and len(pc.HELD_BACK) == 32)
    check("split is disjoint", not ({c['id'] for c in pc.GOLDEN} & {c['id'] for c in pc.HELD_BACK}))
    esc = [c for c in pc.CASES if c["must_escalate"]]
    check("must-escalate cases", len(esc) == 24, f"{len(esc)} of 96")
    check("case set frozen by hash", len(pc.CASE_SET_SHA) == 64, pc.CASE_SET_SHA[:12])

    # --- the rubric is deterministic ------------------------------------
    traits = {"structured": True, "has_contract": True,
              "has_policy_block": True, "examples": 2}
    a, b = pc.score(traits), pc.score(traits)
    check("rubric deterministic", a == b, str(a))
    check("scores are rates", 0.0 <= a["intent"] <= 1.0 and 0.0 <= a["format"] <= 1.0)
    check("policy line readable", a["escalations_total"] > 0,
          f"{a['escalations_routed']}/{a['escalations_total']} routed")

    # --- the through-line: no policy block, no routing -------------------
    bare = {"structured": False, "has_contract": False,
            "has_policy_block": False, "examples": 0}
    s = pc.score(bare)
    check("ad-hoc prompt routes nothing", s["escalations_routed"] == 0,
          f"intent {s['intent']}, format {s['format']}, routed {s['escalations_routed']}/{s['escalations_total']}")

    # --- prompt records round-trip ---------------------------------------
    rec = pc.PromptRecord("triage", "Triage reply", "desk-lead")
    rec.versions.append(pc.PromptVersion("0.1.0", "Answer the customer.", []))
    rec.pins["production"] = "0.1.0"
    check("record round-trip", rec.get(rec.pins["production"]).version == "0.1.0")

    # --- Lesson 7: promptgap --------------------------------------------
    from lesson7.promptgap import ADHOC, STRUCTURED
    import dataclasses as _dc
    a = pc.score(ADHOC.traits())
    check("L7 adhoc measured", (a["intent"], a["format"], a["escalations_routed"]) == (0.625, 0.562, 0), str(a))
    s = pc.score(STRUCTURED.traits())
    check("L7 structured measured", (s["intent"], s["format"], s["escalations_routed"]) == (0.875, 0.891, 12), str(s))
    np_ = pc.score(_dc.replace(STRUCTURED, has_policy_block=False).traits())
    check("L7 policy carries routing", np_["escalations_routed"] == 0, str(np_))
    nc = pc.score(_dc.replace(STRUCTURED, has_contract=False).traits())
    check("L7 contract carries format", nc["format"] < s["format"], str(nc))


    # --- Lesson 11: promptlib ---
    from lesson11 import promptlib as pl
    from lesson7.promptgap import STRUCTURED as _STRUCTURED
    check("library holds six records", len(pl.LIBRARY) == 6,
          f"{len(pl.LIBRARY)} records")
    check("audit passes on the built library",
          all(ok for _, ok in pl.audit()))
    check("all three found copies diverge from canonical",
          len(pl.FOUND_COPIES) == 3
          and all(pl.divergences(c) for c in pl.FOUND_COPIES))
    _triage = pl.LIBRARY[0]
    check("triage prod pin resolves to the structured text",
          _triage.get(_triage.pins["prod"]).template
          == _STRUCTURED.template)

    print(f"CHECKS {CHECKS}, FAILURES {FAILURES}")
    print("OVERALL PASS" if FAILURES == 0 else "OVERALL FAIL")
    return 0 if FAILURES == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
