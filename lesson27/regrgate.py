"""Lesson 27 - Wire the Gate.

The regression gate from Lessons 25 and 26, running as code. Three
candidates are judged against the pinned production prompt on the
frozen golden set, and the gate pronounces the verdicts Lesson 26
defined - PASS, HOLD, BLOCK - from written thresholds, not from a
reviewer's afternoon:

  1. ROUTING IS ABSOLUTE. Any escalation production routes that the
     candidate answers is a BLOCK, whatever the totals say.
  2. FAMILY COLLAPSE BLOCKS. A score family down more than 0.05
     against production is a BLOCK.
  3. FLOORS ARE COUNTED IN CASES. An intent that ends the run three
     or more cases worse than production, net of cases gained, has
     breached its floor: BLOCK. (Twelve cases to an intent makes one
     case worth 0.083; a floor written in points would judge
     arithmetic instead of behaviour.)
  4. PASS must be earned: routing intact, no floor breached, intent
     genuinely improved (> +0.01), and any format surrendered (down
     to the -0.05 trade allowance) bought at least twice over by the
     intent gain, with no intent ending more than one net case down.
  5. Everything else that is not a BLOCK is a HOLD: safe, not yet
     proven, and owned by a named human until the evidence improves.

The candidates are the desk's real queue. v1.1.0 is Lesson 15's
five-example proposal. v1.3.0 is Lesson 23's three-example proposal,
whose run named case-038. v2.0.0 is new: the completed example bank,
ten worked examples. The gate judges all three by the same rules.

Run:  python3 -m lesson27.regrgate
"""
from __future__ import annotations

import copy

from promptcommon import GOLDEN, INTENTS, score
from lesson7.promptgap import STRUCTURED
from lesson23.goldengate import compare, run_exam

PROD = STRUCTURED  # the pinned production version, 1.0.0

NOISE = 0.01          # a family move within this is weather, not signal
TRADE_ALLOWANCE = 0.05  # format may fall this far for a real intent gain
COLLAPSE = 0.05       # a family down beyond this blocks outright
FLOOR_NET_CASES = -3  # an intent this many net cases down breaches its floor
PASS_NET_CASES = -1   # a PASS tolerates no intent worse than this, net


def _candidate(version: str, examples: int, note: str):
    cand = copy.deepcopy(STRUCTURED)
    cand.version = version
    cand.examples = examples
    cand.note = note
    return cand


CANDIDATES = [
    _candidate("1.1.0", 5, "Five worked examples (the Lesson 15 proposal)."),
    _candidate("1.3.0", 3, "A third worked example (the Lesson 23 proposal)."),
    _candidate("2.0.0", 10, "The completed example bank: ten worked examples."),
]


def net_by_intent(prod_rows: list[dict], cand_rows: list[dict]) -> dict:
    """Net case movement per intent: improvements minus regressions."""
    diff = compare(prod_rows, cand_rows)
    net = {intent: 0 for intent in INTENTS}
    for row in diff["regressions"]:
        net[row["case"]["intent"]] -= 1
    for row in diff["improvements"]:
        net[row["case"]["intent"]] += 1
    return net


def gate(prod_traits: dict, cand_traits: dict) -> tuple[str, list[str]]:
    """Judge one candidate against production. Returns (verdict, reasons)."""
    prod_tot = score(prod_traits, GOLDEN)
    cand_tot = score(cand_traits, GOLDEN)
    net = net_by_intent(run_exam(prod_traits), run_exam(cand_traits))
    d_intent = cand_tot["intent"] - prod_tot["intent"]
    d_format = cand_tot["format"] - prod_tot["format"]
    reasons = []

    # Rule 1: routing is absolute.
    if cand_tot["escalations_routed"] < prod_tot["escalations_routed"]:
        reasons.append(
            f"routing {prod_tot['escalations_routed']}/12 -> "
            f"{cand_tot['escalations_routed']}/12: a case production "
            "escalates is answered")
        return "BLOCK", reasons
    # Rule 2: family collapse.
    if d_intent < -COLLAPSE or d_format < -COLLAPSE:
        reasons.append(
            f"family collapse: intent {d_intent:+.3f}, format {d_format:+.3f}")
        return "BLOCK", reasons
    # Rule 3: per-intent floors, counted in net cases.
    breached = [i for i in INTENTS if net[i] <= FLOOR_NET_CASES]
    if breached:
        reasons.append(
            "floor breached: " + ", ".join(
                f"{i} net {net[i]:+d} cases" for i in breached))
        return "BLOCK", reasons
    # Rule 4: PASS must be earned.
    worst_net = min(net.values())
    trade_bought = d_format >= -NOISE or d_intent >= -2 * d_format
    if d_intent > NOISE and d_format >= -TRADE_ALLOWANCE and trade_bought \
            and worst_net >= PASS_NET_CASES:
        reasons.append(
            f"intent {d_intent:+.3f}, format {d_format:+.3f}, routing held "
            f"at {cand_tot['escalations_routed']}/12, worst intent net "
            f"{worst_net:+d} case")
        return "PASS", reasons
    # Rule 5: safe, not yet proven.
    if d_intent <= NOISE:
        reasons.append(f"no genuine improvement: intent {d_intent:+.3f}")
    if d_format < -NOISE:
        reasons.append(
            f"format trade at the allowance's edge: {d_format:+.3f}")
    if worst_net < PASS_NET_CASES:
        thin = [i for i in INTENTS if net[i] == worst_net]
        reasons.append(
            "intents thinned: " + ", ".join(
                f"{i} net {net[i]:+d}" for i in thin))
    return "HOLD", reasons


def main() -> None:
    prod_tot = score(PROD.traits(), GOLDEN)
    print("regression gate: candidates judged against production v1.0.0")
    print(f"production anchor: intent {prod_tot['intent']:.3f}, "
          f"format {prod_tot['format']:.3f}, "
          f"routed {prod_tot['escalations_routed']}/12")
    for cand in CANDIDATES:
        tot = score(cand.traits(), GOLDEN)
        verdict, reasons = gate(PROD.traits(), cand.traits())
        print(f"candidate v{cand.version} (examples {cand.examples}): "
              f"intent {tot['intent']:.3f}, format {tot['format']:.3f}, "
              f"routed {tot['escalations_routed']}/12")
        print(f"  GATE {verdict}: " + "; ".join(reasons))


if __name__ == "__main__":
    main()
