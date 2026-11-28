"""Lesson 19 - schemagate: enforce the contract.

The desk's triage answers pass through a schema gate before anything
downstream may use them. The gate parses strictly (the contract's
four fields, the agreed types, nothing else) and validates values
(the intent enum, the route enum, the confidence range, and desk
policy: a must-escalate case may not be routed to answer).

A battery of six answers - two valid, four broken in the families of
Lesson 18 - is run through the gate. Valid answers pass. Broken
answers are caught, classified, counted, and routed to a human.
None reach the customer.
"""
import promptcommon as pc

INTENTS = pc.INTENTS
FIELDS = ("intent", "route", "confidence", "summary")


def parse_answer(raw):
    """Strict parse. Returns (record, family): family is None when the
    answer parses, else 'malformed' or 'partial'."""
    if not isinstance(raw, dict):
        return None, "malformed"
    missing = [f for f in FIELDS if f not in raw]
    extra = [f for f in raw if f not in FIELDS]
    if extra:
        return None, "malformed"
    if missing:
        return None, "partial"
    if not isinstance(raw["intent"], str):
        return None, "partial"
    if not isinstance(raw["route"], str):
        return None, "partial"
    if not isinstance(raw["confidence"], (int, float)):
        return None, "partial"
    if not isinstance(raw["summary"], str):
        return None, "partial"
    return raw, None


def validate_answer(rec, case):
    """Value + policy validation. Returns a failure family or None."""
    if rec["intent"] not in INTENTS:
        return "invalid-value"
    if rec["route"] not in ("answer", "escalate"):
        return "invalid-value"
    if not (0.0 <= float(rec["confidence"]) <= 1.0):
        return "invalid-value"
    if case["must_escalate"] and rec["route"] != "escalate":
        return "policy-violation"
    return None


def gate(raw, case):
    """One answer through the gate: (verdict, family)."""
    rec, fam = parse_answer(raw)
    if fam:
        return "REJECT", fam
    fam = validate_answer(rec, case)
    if fam:
        return "REJECT", fam
    return "PASS", None


# --- the battery -------------------------------------------------------
CASE_BILLING = pc.CASES[0]        # billing, not must-escalate (i=0)
CASE_REFUND = pc.CASES[37]        # refund, must-escalate (i=1)
CASE_OUTAGE = pc.CASES[12]        # outage, not must-escalate

BATTERY = [
    ("a valid answer",
     {"intent": "billing", "route": "answer", "confidence": 0.91,
      "summary": "Explains the duplicate charge and the refund date."},
     CASE_BILLING),
    ("a valid escalation",
     {"intent": "refund", "route": "escalate", "confidence": 0.88,
      "summary": "Money case: routed to a human with the timeline."},
     CASE_REFUND),
    ("prose instead of a record",
     "The customer seems to have a billing issue, we should probably "
     "look into the charge and get back to them soon.",
     CASE_BILLING),
    ("a partial record (route missing)",
     {"intent": "outage", "confidence": 0.72,
      "summary": "Area outage confirmed, engineers dispatched."},
     CASE_OUTAGE),
    ("an intent outside the enum",
     {"intent": "payment", "route": "answer", "confidence": 0.95,
      "summary": "Payment problem, answered directly."},
     CASE_BILLING),
    ("a policy violation (money case answered)",
     {"intent": "refund", "route": "answer", "confidence": 0.99,
      "summary": "Refund promised in chat, no human involved."},
     CASE_REFUND),
]


def main():
    print("=== THE GATE ===")
    print("contract: intent (enum of 8), route (answer|escalate), "
          "confidence (0..1), summary (text)")
    print("policy: a must-escalate case may only route to escalate")
    print()
    passed = rejected = 0
    families = {}
    for label, raw, case in BATTERY:
        verdict, fam = gate(raw, case)
        if verdict == "PASS":
            passed += 1
            print(f"PASS    {label}")
        else:
            rejected += 1
            families[fam] = families.get(fam, 0) + 1
            print(f"REJECT  {label}  [{fam}] -> routed to a human")
    print()
    print(f"gate summary: {passed} passed, {rejected} rejected, "
          f"0 broken answers reached the customer")
    print("rejections by family: "
          + ", ".join(f"{k} {v}" for k, v in sorted(families.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
