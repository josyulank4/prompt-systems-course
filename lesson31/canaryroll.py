"""Lesson 31 DEMO - canaryroll: canary the change.

The gate-passed candidate (v2.0.0, ten examples) meets live traffic.
The live stream here is the desk's held-back traffic - the 32 cases
the golden exam never graded, including all twelve escalation cases
the golden set does not contain at all. Customers are bucketed by a
hash of their key (Lesson 30); the flag sends buckets 0-4 (5%) to the
candidate. Both arms are read per case on the same stream.

The lesson: the routed totals TIE, 11/12 against 11/12 - and the
canary still aborts, because routing is judged per case, not by
count. Case-090, an escalation, is routed by production and answered
by the candidate. One such case breaks the abort line on its own.
The boundary returns to zero; the pin never moves.
"""
from __future__ import annotations

import hashlib
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from promptcommon import HELD_BACK, _score_one  # noqa: E402
from lesson7.promptgap import STRUCTURED  # noqa: E402

PROD = STRUCTURED  # v1.0.0, two examples - the pinned production prompt
CANDIDATE = replace(STRUCTURED, version="2.0.0", examples=10,
                    note="The completed example bank: ten worked examples.")

FLAG = {"candidate": "2.0.0", "boundary": 5, "owner": "desk-lead",
        "experiment": "canary of gate-passed v2.0.0", "state": "open"}


def bucket_of(customer_key: str) -> int:
    """Deterministic bucket 0-99 for a stable customer key."""
    digest = hashlib.sha256(customer_key.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def serve(traits: dict, cases) -> list[dict]:
    """Per-case live rows for one version over the traffic stream."""
    return [_score_one(traits, case) for case in cases]


def canary_report() -> dict:
    prod_rows = serve(PROD.traits(), HELD_BACK)
    cand_rows = serve(CANDIDATE.traits(), HELD_BACK)
    prod_routed = sum(1 for r in prod_rows if r["routed"])
    cand_routed = sum(1 for r in cand_rows if r["routed"])
    answered = []  # must-escalate cases production routes, candidate answers
    for case, pr, cr in zip(HELD_BACK, prod_rows, cand_rows):
        if case["must_escalate"] and pr["routed"] and not cr["routed"]:
            answered.append(case["id"])
    return {"prod_routed": prod_routed, "cand_routed": cand_routed,
            "answered": answered,
            "abort": len(answered) > 0}


def main() -> int:
    stream = HELD_BACK
    esc = sum(1 for c in stream if c["intent"] == "escalation")
    print("canary: candidate v2.0.0 at boundary 5 (buckets 0-4), "
          "production v1.0.0 holds the rest")
    print(f"live stream: {len(stream)} held-back cases "
          f"({esc} escalation - an intent the golden set never grades)")
    rep = canary_report()
    print(f"live routed: production {rep['prod_routed']}/12, "
          f"candidate {rep['cand_routed']}/12 - the totals tie")
    for cid in rep["answered"]:
        print(f"ABORT LINE BROKEN: {cid} (escalation) is routed by "
              f"production and answered by the candidate")
    if rep["abort"]:
        print("CANARY ABORT: boundary back to 0, pin stays at v1.0.0; "
              "the candidate returns with live evidence attached")
    else:
        print("CANARY HOLDS: no abort line broken; the ladder may climb")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
