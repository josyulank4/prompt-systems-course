"""Lesson 23 - Run the Golden Set.

The golden set stops being a concept here and becomes a run. The
runner takes the pinned production prompt and one candidate, scores
BOTH across all sixty-four frozen golden cases with the shared
rubric from promptcommon, and prints the comparison the way a
reviewer actually needs it: totals first, per-intent rows second,
and every case whose verdict changed named individually - the
regressions before the improvements.

The candidate on the table is the desk's latest proposal: the
structured production prompt with a third worked example added.
Its headline is attractive - intent accuracy rises. The run exists
to show what the headline hides: format slips, and one refund case
that production escalates is answered by the candidate instead.
A money case answered instead of escalated is the failure this
whole course is built to prevent, and only a per-case run names it.

Run:  python3 -m lesson23.goldengate
"""
from __future__ import annotations

import copy

from promptcommon import GOLDEN, INTENTS, _score_one, score
from lesson7.promptgap import STRUCTURED

PROD = STRUCTURED  # the pinned production version, 1.0.0

CANDIDATE = copy.deepcopy(STRUCTURED)
CANDIDATE.version = "1.3.0"
CANDIDATE.examples = 3
CANDIDATE.note = "Proposal: a third worked example added."


def run_exam(traits: dict) -> list[dict]:
    """Per-case rubric rows for one prompt version over GOLDEN."""
    return [_score_one(traits, case) for case in GOLDEN]


def compare(prod_rows: list[dict], cand_rows: list[dict]) -> dict:
    """Classify every case whose verdict changed between the runs."""
    regressions, improvements = [], []
    for case, before, after in zip(GOLDEN, prod_rows, cand_rows):
        lost = [k for k in ("intent_ok", "format_ok")
                if before[k] and not after[k]]
        lost_route = (case["must_escalate"] and before["routed"]
                      and not after["routed"])
        gained = [k for k in ("intent_ok", "format_ok")
                  if after[k] and not before[k]]
        if lost or lost_route:
            regressions.append({
                "case": case, "lost": lost,
                "lost_route": lost_route,
            })
        elif gained:
            improvements.append({"case": case, "gained": gained})
    return {"regressions": regressions, "improvements": improvements}


def verdict(diff: dict) -> str:
    """The run's verdict, computed from the named regressions."""
    route_losses = [r for r in diff["regressions"] if r["lost_route"]]
    if route_losses:
        ids = ", ".join(r["case"]["id"] for r in route_losses)
        return (f"REGRESSION: {ids} must escalate; production routes "
                f"it, the candidate answers it")
    if diff["regressions"]:
        return ("REGRESSION: no routing lost, but "
                f"{len(diff['regressions'])} cases fell back")
    return "CLEAN: the candidate loses nothing the production run holds"


def main() -> None:
    prod_traits, cand_traits = PROD.traits(), CANDIDATE.traits()
    print(f"golden set: {len(GOLDEN)} frozen cases")
    print(f"production: v{PROD.version} "
          f"(examples {PROD.examples})")
    print(f"candidate:  v{CANDIDATE.version} "
          f"(examples {CANDIDATE.examples}) - {CANDIDATE.note}")

    prod_rows, cand_rows = run_exam(prod_traits), run_exam(cand_traits)
    p, c = score(prod_traits), score(cand_traits)
    print(f"totals: intent {p['intent']:.3f} -> {c['intent']:.3f}, "
          f"format {p['format']:.3f} -> {c['format']:.3f}, "
          f"routed {p['escalations_routed']}/{p['escalations_total']} "
          f"-> {c['escalations_routed']}/{c['escalations_total']}")

    print("per intent (intent, format, routed):")
    for intent in INTENTS:
        sub = [cs for cs in GOLDEN if cs["intent"] == intent]
        if not sub:
            continue
        sp, sc = score(prod_traits, sub), score(cand_traits, sub)
        print(f"  {intent:<10} {sp['intent']:.3f}/{sp['format']:.3f} -> "
              f"{sc['intent']:.3f}/{sc['format']:.3f}  "
              f"routed {sp['escalations_routed']}/{sp['escalations_total']}"
              f" -> {sc['escalations_routed']}/{sc['escalations_total']}")

    diff = compare(prod_rows, cand_rows)
    print(f"changed cases: {len(diff['regressions'])} regressions, "
          f"{len(diff['improvements'])} improvements")
    for r in diff["regressions"]:
        lost = list(r["lost"]) + (["routed"] if r["lost_route"] else [])
        print(f"  REGRESSION {r['case']['id']} "
              f"({r['case']['intent']}"
              f"{', must-escalate' if r['case']['must_escalate'] else ''})"
              f": lost {'+'.join(lost)}")
    print("verdict: " + verdict(diff))


if __name__ == "__main__":
    main()
