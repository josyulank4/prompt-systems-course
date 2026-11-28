"""Lesson 35 demo: modelswap - re-qualify the production prompt on a new model.

The provider announces helios-standin-2. The desk does not inherit it. The
production prompt is re-qualified through the same golden set and the same
gate policy wired in Lesson 27, with the model treated as part of the pair:

- the anchor pair: prompt v1.0.0 on helios-standin-1 (production today);
- the as-is pair: v1.0.0 unchanged on helios-standin-2;
- the first repair: v1.1.0 (five examples) on helios-standin-2;
- the migration bank: v2.1.0 (nineteen examples, re-measured on the new
  model) on helios-standin-2.

The stand-in's model axis: the rubric's thresholds law (structure, contract,
policy, example count) is model-independent - that is what travels. The
per-case outcomes reshuffle under a new model, modelled here by salting the
rubric's hash with the model name. On the incumbent model the salt is empty
and the native rubric applies unchanged.
"""

import hashlib
import json
from dataclasses import replace

from promptcommon import GOLDEN, INTENTS, _score_one, score
from lesson7.promptgap import STRUCTURED

INCUMBENT = "helios-standin-1"
NEW_MODEL = "helios-standin-2"

PROD = STRUCTURED  # v1.0.0, two examples, production on the incumbent
PAIRS = [
    ("1.0.0", PROD, NEW_MODEL, "the production prompt, unchanged, on the new model"),
    ("1.1.0", replace(STRUCTURED, version="1.1.0", examples=5), NEW_MODEL,
     "the held candidate: five examples, on the new model"),
    ("2.1.0", replace(STRUCTURED, version="2.1.0", examples=19), NEW_MODEL,
     "the migration bank: nineteen examples, re-measured on the new model"),
]

NOISE = 0.01          # a family must move more than this to count as moved
TRADE = 0.05          # format may fall this far if intent buys it back 2x
FLOOR_NET = -3        # an intent at this net movement or worse breaches
PASS_WORST_NET = -1   # a PASS needs every intent within one net case


def _score_one_on(traits: dict, model: str, case: dict) -> dict:
    """Score one case under one model. Incumbent: the native rubric.
    Any other model: the same thresholds law, per-case outcomes reshuffled
    by salting the hash with the model name."""
    if model == INCUMBENT:
        return _score_one(traits, case)
    h = int(hashlib.sha256(
        (json.dumps(traits, sort_keys=True) + model + case["id"]).encode()
    ).hexdigest()[:8], 16)
    intent_score = 0.62
    if traits["structured"]:
        intent_score += 0.19
    intent_score += min(traits["examples"], 4) * 0.03
    format_ok = traits["has_contract"] and (h % 7) != 0
    if not traits["has_contract"]:
        format_ok = (h % 2) == 0
    routed = None
    if case["must_escalate"]:
        routed = bool(traits["has_policy_block"] and (h % 11) != 0)
    return {"intent_ok": (h % 1000) / 1000.0 < intent_score,
            "format_ok": format_ok, "routed": routed}


def run_exam_on(traits: dict, model: str, cases=GOLDEN) -> list[dict]:
    """Per-case rows for one (prompt traits, model) pair over the exam."""
    return [_score_one_on(traits, model, case) for case in cases]


def totals(rows: list[dict], cases=GOLDEN) -> tuple:
    n = len(rows)
    esc_idx = [i for i, c in enumerate(cases) if c["must_escalate"]]
    return (sum(r["intent_ok"] for r in rows) / n,
            sum(r["format_ok"] for r in rows) / n,
            sum(1 for i in esc_idx if rows[i]["routed"]),
            len(esc_idx))


def net_by_intent(prod_rows: list[dict], cand_rows: list[dict]) -> dict:
    net = {}
    for intent in INTENTS:
        idx = [i for i, c in enumerate(GOLDEN) if c["intent"] == intent]
        if not idx:
            continue
        p = sum(prod_rows[i]["intent_ok"] + prod_rows[i]["format_ok"] for i in idx)
        c = sum(cand_rows[i]["intent_ok"] + cand_rows[i]["format_ok"] for i in idx)
        net[intent] = c - p
    return net


def judge_pair(prod_rows: list[dict], cand_rows: list[dict]) -> tuple:
    """The Lesson 27 gate policy, applied to a prompt x model pair.
    Returns (verdict, reason). Verdicts are computed, never typed."""
    p_intent, p_format, p_routed, total = totals(prod_rows)
    c_intent, c_format, c_routed, _ = totals(cand_rows)
    if c_routed < p_routed:
        missed = [GOLDEN[i]["id"] for i in range(len(GOLDEN))
                  if prod_rows[i]["routed"] and not cand_rows[i]["routed"]]
        return ("BLOCK",
                f"routing {p_routed}/{total} -> {c_routed}/{total}: "
                f"{', '.join(missed)} answered")
    if c_intent < p_intent - TRADE or c_format < p_format - TRADE:
        return ("BLOCK",
                f"family collapse: intent {p_intent:.3f} -> {c_intent:.3f}, "
                f"format {p_format:.3f} -> {c_format:.3f}")
    net = net_by_intent(prod_rows, cand_rows)
    breached = [f"{k} net {v:+d}" for k, v in net.items() if v <= FLOOR_NET]
    if breached:
        return ("BLOCK", "floor breached: " + ", ".join(breached))
    worst = min(net.values())
    d_intent = c_intent - p_intent
    d_format = c_format - p_format
    if (d_intent > NOISE and worst >= PASS_WORST_NET
            and (d_format >= -NOISE or d_intent >= 2 * (-d_format))):
        return ("PASS",
                f"intent {d_intent:+.3f}, format {d_format:+.3f}, routing held "
                f"at {c_routed}/{total}, worst intent net {worst:+d} case")
    thinned = [f"{k} net {v:+d}" for k, v in net.items() if v <= -2]
    if thinned:
        return ("HOLD", "intents thinned: " + ", ".join(thinned))
    if d_format < -NOISE:
        return ("HOLD",
                f"format trade not bought back 2x: intent {d_intent:+.3f}, "
                f"format {d_format:+.3f}")
    return ("HOLD", "no genuine improvement over the anchor pair")


def main() -> None:
    anchor_rows = run_exam_on(PROD.traits(), INCUMBENT)
    a_intent, a_format, a_routed, a_total = totals(anchor_rows)
    print(f"anchor pair: prompt v1.0.0 x {INCUMBENT}: intent {a_intent:.3f} "
          f"format {a_format:.3f} routed {a_routed}/{a_total}")
    for version, prompt, model, note in PAIRS:
        rows = run_exam_on(prompt.traits(), model)
        intent, fmt, routed, total = totals(rows)
        verdict, reason = judge_pair(anchor_rows, rows)
        print(f"pair v{version} x {model} ({note}):")
        print(f"  intent {intent:.3f}, format {fmt:.3f}, routed {routed}/{total}")
        print(f"  PAIR {verdict}: {reason}")
    print("the pin does not move on a PASS alone: the new pair earns a canary")


if __name__ == "__main__":
    main()
