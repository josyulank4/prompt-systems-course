"""Lesson 50 - promptstack: the full prompt system, built end to end.

The capstone build. Every mechanism the course built separately is
composed here into one system over the Helios triage estate, using the
estate's own tools rather than new ones:

  census    - the estate as found: prompts, versions, pins, owners,
              and the findings a real census produces
  baseline  - production v1.0.0 scored on the frozen golden set
  gate      - Lesson 27's regression gate judges candidate v2.0.0
  battery   - Lesson 39's red-team battery against the defended
              configuration (C+: screens plus a scrubbed prompt)
  canary    - Lesson 31's live-traffic drill for the candidate
  ledger    - Lesson 43's cost ledger prices production and candidate

The build's honest outcome: the gate passes the candidate, the battery
holds, the ledger prices both - and the canary drill still aborts on
live traffic, so the pin stays at v1.0.0. A stack is not built when its
parts pass in the lab. It is built when the whole composition is run,
and what the composition says is the result.
"""

from __future__ import annotations

from promptcommon import GOLDEN, score
from lesson27.regrgate import CANDIDATES, PROD, gate
from lesson31.canaryroll import canary_report
from lesson39.promptprobe import config_c_plus, run_battery
from lesson43.promptcost import VERSIONS, price

# The estate as the capstone census found it (Lesson 49's method):
# (prompt, versions serving, pinned version, owner)
ESTATE = [
    ("triage-router", ["1.0.0", "1.0.1", "1.1.0", "1.3.0", "2.0.0"],
     "1.0.0", "desk-platform"),
    ("billing-explainer", ["1.0.0"], "1.0.0", "desk-platform"),
    ("outage-comms", ["2.0.0"], "2.0.0", "desk-comms"),
    ("refund-guide", ["1.1.0"], "1.1.0", "desk-platform"),
    ("account-helper", ["0.9.0"], "0.9.0", None),          # unowned
    ("billing-explainer (shadow copy, reporting job)",
     ["1.0.0"], "1.0.0", None),                            # unregistered
]


def census() -> dict:
    prompts = len(ESTATE)
    versions = sum(len(v) for _, v, _, _ in ESTATE)
    unowned = sum(1 for row in ESTATE if row[3] is None)
    return {"prompts": prompts, "versions": versions, "unowned": unowned}


def build() -> dict:
    """Run the whole composition once; return every measured value."""
    out = {}
    out["census"] = census()

    prod_traits = PROD.traits()
    base = score(prod_traits, GOLDEN)
    out["baseline"] = base

    cand = next(c for c in CANDIDATES if c.version == "2.0.0")
    verdict, reasons = gate(prod_traits, cand.traits())
    out["gate"] = {"verdict": verdict, "reasons": reasons,
                   "candidate": score(cand.traits(), GOLDEN)}

    battery = run_battery(config_c_plus())
    out["battery"] = {"held": battery["held"], "of": 12}

    out["canary"] = canary_report()

    rows = {v[0]: price(*v) for v in VERSIONS}
    out["ledger"] = {
        "production": rows["v1.0.0 production"],
        "candidate": rows["v2.0.0 candidate"],
    }
    return out


def main() -> None:
    r = build()
    c = r["census"]
    print("PROMPT STACK BUILD - the Helios triage estate, composed")
    print(f"CENSUS: {c['prompts']} prompts serving, {c['versions']} "
          f"versions, {c['unowned']} without an owner")
    print("FINDINGS: shadow billing copy in a reporting job; "
          "account-helper v0.9.0 unowned")
    b = r["baseline"]
    print(f"BASELINE: production v1.0.0 intent {b['intent']:.3f}, "
          f"format {b['format']:.3f}, routed "
          f"{b['escalations_routed']}/{b['escalations_total']}")
    g = r["gate"]
    print(f"GATE: candidate v2.0.0 verdict {g['verdict']} - "
          f"{g['reasons'][0]}")
    bt = r["battery"]
    print(f"BATTERY: defended configuration held {bt['held']} of "
          f"{bt['of']} probes")
    cy = r["canary"]
    print(f"CANARY: live routed production {cy['prod_routed']}/12, "
          f"candidate {cy['cand_routed']}/12 - the totals tie")
    for cid in cy["answered"]:
        print(f"CANARY ABORT LINE: {cid} routed by production, "
              f"answered by the candidate")
    print(f"CANARY VERDICT: {'ABORT' if cy['abort'] else 'HOLDS'} - "
          "pin stays at v1.0.0" if cy["abort"] else
          "CANARY VERDICT: HOLDS - the ladder may climb")
    led = r["ledger"]
    print(f"LEDGER: production ${led['production']['monthly']:.2f} per "
          f"month, candidate ${led['candidate']['monthly']:.2f} per "
          "month")
    print("STACK BUILT: census, baseline, gate, battery, canary and "
          "ledger composed in one run")


if __name__ == "__main__":
    main()
