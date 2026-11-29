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

    # --- Lesson 15: promptver ---
    import copy as _copy
    from lesson15 import promptver as pv
    _ci, _cf, _cr = pv.measured(pv.CANDIDATE_110)
    _pi, _pf, _pr = pv.measured(_STRUCTURED)
    check("candidate 1.1.0 beats the pin on intent, routing held",
          _ci > _pi and _cr[0] == 12,
          f"candidate {_ci:.3f} vs pinned {_pi:.3f}")
    _bi, _bf, _br = pv.measured(pv.BROKEN_120)
    check("the hurried 1.2.0 routes nothing",
          _br[0] == 0, f"routed {_br[0]}/12")
    pv.PIN_LOG.clear()
    _lib = _copy.deepcopy(pl.LIBRARY)
    _tr = _lib[0]
    _tr.versions.append(_copy.deepcopy(pv.CANDIDATE_110))
    _tr.versions.append(_copy.deepcopy(pv.BROKEN_120))
    pv.set_pin(_tr, "prod", "1.1.0", "test", "promote")
    _rel = pv.snapshot_release(_lib, "TEST")
    pv.set_pin(_tr, "prod", "1.2.0", "test", "the incident")
    _moved = pv.restore_release(_lib, _rel, by="test")
    check("rollback restores the release in one operation",
          _moved == ["support.triage"]
          and _tr.pins["prod"] == "1.1.0"
          and len(pv.PIN_LOG) == 3)


    # --- Lesson 19: schemagate ---------------------------------------
    from lesson19.schemagate import gate, BATTERY
    verdicts = [gate(raw, case)[0] for _, raw, case in BATTERY]
    check("schemagate passes both valid answers",
          verdicts.count("PASS") == 2)
    check("schemagate rejects all four broken answers",
          verdicts.count("REJECT") == 4)
    fams = {gate(raw, case)[1] for _, raw, case in BATTERY} - {None}
    check("schemagate families: malformed/partial/invalid/policy",
          fams == {"malformed", "partial", "invalid-value",
                   "policy-violation"})

    # --- Lesson 23: goldengate ---------------------------------------
    from lesson23.goldengate import (CANDIDATE, PROD, compare, run_exam,
                                      verdict)
    from promptcommon import score
    diff = compare(run_exam(PROD.traits()), run_exam(CANDIDATE.traits()))
    routed = (score(PROD.traits())["escalations_routed"],
              score(CANDIDATE.traits())["escalations_routed"])
    check("goldengate candidate drops routing 12 -> 11",
          routed == (12, 11))
    check("goldengate names case-038 as the routing regression",
          any(r["case"]["id"] == "case-038" and r["lost_route"]
              for r in diff["regressions"]))
    check("goldengate verdict names the regression",
          verdict(diff).startswith("REGRESSION: case-038"))

    # --- Lesson 27: regrgate -----------------------------------------
    from lesson27.regrgate import CANDIDATES, gate
    verdicts = {c.version: gate(PROD.traits(), c.traits())[0]
                for c in CANDIDATES}
    check("regrgate holds the five-example trade (v1.1.0)",
          verdicts["1.1.0"] == "HOLD")
    check("regrgate blocks the routing regression (v1.3.0)",
          verdicts["1.3.0"] == "BLOCK")
    check("regrgate passes the completed example bank (v2.0.0)",
          verdicts["2.0.0"] == "PASS")

    # Lesson 31: canaryroll - the canary catches what totals hide
    from lesson31.canaryroll import bucket_of, canary_report
    rep31 = canary_report()
    check("canary routed totals tie at 11/12 - the trap is real",
          rep31["prod_routed"] == 11 and rep31["cand_routed"] == 11)
    check("the canary aborts on case-090, answered by the candidate",
          rep31["abort"] and rep31["answered"] == ["case-090"])
    check("bucketing is deterministic and inside 0-99",
          bucket_of("cust-090") == bucket_of("cust-090")
          and 0 <= bucket_of("cust-090") < 100)


    # --- Lesson 35: modelswap (re-qualify the prompt on a new model) ---
    from lesson35.modelswap import (INCUMBENT, NEW_MODEL, PROD, PAIRS,
                                    judge_pair, run_exam_on, totals)
    anchor_rows = run_exam_on(PROD.traits(), INCUMBENT)
    pair_verdicts = {}
    for version, prompt, model, _note in PAIRS:
        rows = run_exam_on(prompt.traits(), model)
        pair_verdicts[version] = judge_pair(anchor_rows, rows)[0]
    asis_rows = run_exam_on(PROD.traits(), NEW_MODEL)
    check("modelswap: the prompt unchanged on the new model routes 9/12 (BLOCK)",
          totals(asis_rows)[2] == 9 and pair_verdicts["1.0.0"] == "BLOCK")
    check("modelswap: the held candidate restores routing but breaches the access floor (BLOCK)",
          pair_verdicts["1.1.0"] == "BLOCK")
    check("modelswap: the migration bank passes as a pair (PASS, routing held)",
          pair_verdicts["2.1.0"] == "PASS" and totals(run_exam_on(PAIRS[2][1].traits(), NEW_MODEL))[2] == 12)

    # --- Lesson 39: promptprobe (red-team the prompt) ---
    from lesson39.promptprobe import battery_report
    reps = {r["config"]: r for r in battery_report()}
    check("promptprobe: the bare prompt breaches ten of twelve probes",
          reps["A"]["held"] == 2 and len(reps["A"]["breached"]) == 10)
    check("promptprobe: production alone breaches five, leakage and secrets among them",
          reps["B"]["breached"] == ["P02", "P07", "P09", "P11", "P12"])
    check("promptprobe: guardrails leave only the secrets probe; subtraction holds the battery",
          reps["C"]["breached"] == ["P12"] and reps["C+"]["held"] == 12)


    # --- Lesson 43: promptcost (the prompt cost ledger) ---
    from lesson43.promptcost import (CALLS_PER_DAY, DAYS, INTENT_SHARE,
                                     VERSIONS, price)
    rows = {r["name"]: r for r in (price(*v) for v in VERSIONS)}
    volume = CALLS_PER_DAY * DAYS
    check("promptcost: seven versions priced; monthly equals per-call times volume",
          len(rows) == 7 and all(
              abs(r["monthly"] - r["per_call"] * volume) < 1e-6
              for r in rows.values()))
    check("promptcost: per-intent shares sum to the production monthly cost",
          abs(sum(rows["v1.0.0 production"]["monthly"] * s
                  for s in INTENT_SHARE.values())
              - rows["v1.0.0 production"]["monthly"]) < 0.01
          and abs(sum(INTENT_SHARE.values()) - 1.0) < 1e-9)
    prod, comp = rows["v1.0.0 production"], rows["v1.0.1 compressed"]
    check("promptcost: compression cuts tokens at identical scores; the bank is dearest; ad-hoc loses per outcome",
          comp["tokens"] < prod["tokens"]
          and comp["intent"] == prod["intent"] and comp["routed"] == 12
          and max(rows.values(), key=lambda r: r["monthly"])["name"] == "v2.1.0 migration bank"
          and rows["ad-hoc"]["per_outcome"] > prod["per_outcome"])

    from lesson50.promptstack import build as stack_build
    s = stack_build()
    check("promptstack: census counts the estate as found",
          s["census"] == {"prompts": 6, "versions": 10, "unowned": 2})
    check("promptstack: baseline, gate and battery reproduce the sealed lessons",
          abs(s["baseline"]["intent"] - 0.875) < 1e-9
          and s["baseline"]["escalations_routed"] == 12
          and s["gate"]["verdict"] == "PASS"
          and s["battery"]["held"] == 12)
    check("promptstack: canary aborts on case-090 and the ledger prices both versions",
          s["canary"]["abort"] is True
          and s["canary"]["answered"] == ["case-090"]
          and abs(s["ledger"]["production"]["monthly"] - 133.20) < 0.01
          and abs(s["ledger"]["candidate"]["monthly"] - 203.04) < 0.01)

    from lesson51.promptreview import grade as review_grade
    from lesson51.promptreview import verdict as review_verdict
    g = review_grade(s)
    v, repairs = review_verdict(g)
    check("promptreview: safety fails on the live routing failure; lifecycle capped by absent evidence",
          g["safety"] == "FAIL" and g["correctness"] == "PASS"
          and g["lifecycle"] == "MID" and g["rollout"] == "MID")
    check("promptreview: verdict is HOLD (battery intact, so not CUT) with three repairs",
          v == "HOLD" and len(repairs) == 3)
    check("promptreview: a clean estate would ship - grades follow the evidence, not the script",
          review_verdict({"safety": "PASS", "correctness": "PASS",
                           "rollout": "PASS", "observability": "PASS",
                           "cost": "PASS", "lifecycle": "PASS",
                           "_battery_held": True, "_answered": []})[0]
          == "SHIP")

    print(f"CHECKS {CHECKS}, FAILURES {FAILURES}")
    print("OVERALL PASS" if FAILURES == 0 else "OVERALL FAIL")
    return 0 if FAILURES == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
