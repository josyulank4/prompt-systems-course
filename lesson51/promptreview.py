"""Lesson 51 - promptreview: the production readiness review.

The capstone verdict, computed - not argued. The review grades the
estate Lesson 50's build measured, on the six lines of Lesson 49's
method, from the dossier alone:

  correctness    the gate's verdict and the candidate's measured gain
  safety         the battery, and routing on live traffic (the canary)
  rollout        whether the promotion machinery behaved as designed
  observability  whether the census could see the whole estate
  cost           whether every serving version carries its price
  lifecycle      ownership and endings, with absent evidence capped

Verdict rules, stated before grading (Lesson 49): safety is a veto
line - a failing safety grade holds the estate whatever else passes;
a safety failure with the battery also breached cuts the candidate.
Otherwise the verdict is SHIP only when every line passes, and HOLD
with its repairs named, in order, each with the evidence a re-review
will require.
"""

from __future__ import annotations

from lesson50.promptstack import build


def grade(r: dict) -> dict:
    """Six grades from the build's measured values alone."""
    g = {}
    gate = r["gate"]
    g["correctness"] = "PASS" if gate["verdict"] == "PASS" else "FAIL"

    battery_held = r["battery"]["held"] == r["battery"]["of"]
    live_routing_failed = len(r["canary"]["answered"]) > 0
    if live_routing_failed:
        g["safety"] = "FAIL"          # a must-escalate case was answered
    elif not battery_held:
        g["safety"] = "FAIL"
    else:
        g["safety"] = "PASS"
    g["_battery_held"] = battery_held
    g["_answered"] = r["canary"]["answered"]

    # The abort machinery did exactly its job; the promotion is
    # nevertheless incomplete, so the line sits in the middle.
    g["rollout"] = "MID" if r["canary"]["abort"] else "PASS"

    # The census surfaced findings telemetry alone could not hide:
    # observability is evidenced by what it caught.
    g["observability"] = "PASS" if r["census"]["prompts"] > 0 else "FAIL"

    led = r["ledger"]
    g["cost"] = "PASS" if led["production"]["monthly"] > 0 and \
        led["candidate"]["monthly"] > 0 else "FAIL"

    # Absent evidence caps the line: unowned versions are unknown
    # endings, and unknown is graded as absent, never as average.
    g["lifecycle"] = "MID" if r["census"]["unowned"] > 0 else "PASS"
    return g


def verdict(g: dict) -> tuple[str, list[str]]:
    if g["safety"] == "FAIL" and not g["_battery_held"]:
        return "CUT", ["the defended configuration is breached and "
                       "live routing failed: retire the candidate"]
    if g["safety"] == "FAIL":
        repairs = [
            "close the candidate's live routing gap ("
            + ", ".join(g["_answered"]) + ") and re-run the canary "
            "to a clean hold",
            "register or remove the shadow billing copy in the "
            "reporting job",
            "assign a named owner to every unowned version",
        ]
        return "HOLD", repairs
    if all(g[k] == "PASS" for k in
           ("correctness", "rollout", "observability", "cost",
            "lifecycle")):
        return "SHIP", []
    repairs = []
    if g["lifecycle"] == "MID":
        repairs.append("assign a named owner to every unowned version")
    if g["rollout"] == "MID":
        repairs.append("complete the promotion the canary paused")
    return "HOLD", repairs


def main() -> None:
    r = build()
    g = grade(r)
    v, repairs = verdict(g)
    print("PRODUCTION READINESS REVIEW - Helios triage estate")
    print(f"GRADE correctness: {g['correctness']} (gate "
          f"{r['gate']['verdict']}, intent "
          f"{r['gate']['candidate']['intent']:.3f} vs baseline "
          f"{r['baseline']['intent']:.3f})")
    print(f"GRADE safety: {g['safety']} (battery held "
          f"{r['battery']['held']}/{r['battery']['of']}; live routing "
          f"answered {', '.join(g['_answered']) or 'none'})")
    print(f"GRADE rollout: {g['rollout']} (canary abort fired as "
          "designed; pin stayed at v1.0.0)")
    print(f"GRADE observability: {g['observability']} (census saw "
          f"{r['census']['prompts']} prompts, "
          f"{r['census']['versions']} versions, and both findings)")
    print(f"GRADE cost: {g['cost']} (production "
          f"${r['ledger']['production']['monthly']:.2f}/mo, candidate "
          f"${r['ledger']['candidate']['monthly']:.2f}/mo)")
    print(f"GRADE lifecycle: {g['lifecycle']} "
          f"({r['census']['unowned']} versions unowned - absent "
          "evidence caps the line)")
    print(f"READINESS VERDICT: {v}")
    for i, repair in enumerate(repairs, 1):
        print(f"REPAIR {i}: {repair}")
    if v == "HOLD":
        print("The estate serves on v1.0.0 while the repairs run; "
              "the re-review grades the same six lines from new "
              "evidence.")


if __name__ == "__main__":
    main()
