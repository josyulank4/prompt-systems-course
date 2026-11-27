"""Lesson 7 - Measure the Gap: ad-hoc vs structured, on the frozen set.

The desk's original prompt, exactly as found in the settings box, against
the structured rewrite - same 64 golden cases, same rubric, no opinions.
Then three ablations: remove one ingredient at a time from the structured
prompt and watch which score each ingredient was carrying.

Run:  python3 -m lesson7.promptgap          (the comparison)
      python3 -m lesson7.promptgap --show   (both prompt texts)
"""
from __future__ import annotations

import dataclasses
import sys

import promptcommon as pc

# The desk's original prompt, as found: warm, willing, and carrying no
# structure, no output contract, and no policy block at all. It grew by
# accretion over two years of edits nobody logged.
ADHOC = pc.PromptVersion(
    version="0.1.0",
    template=(
        "You are the friendly helper for Helios support. Read the "
        "customer's message and write them a nice reply that solves "
        "their problem. Be warm and understanding, use your judgement, "
        "and try to handle everything yourself if you possibly can. "
        "Customers like feeling looked after, so keep the tone personal "
        "and do not sound like a robot. The case is: {case_text}"
    ),
    variables=["case_text"],
    temperature=0.7,
    has_policy_block=False,
    has_contract=False,
    examples=0,
    note="the original, as found in the settings box",
)

# The structured rewrite: the same job, declared. A classification line,
# a policy block that names the routing rule, an output contract, and
# two worked examples - the four ingredients Section 1 argues for.
STRUCTURED = pc.PromptVersion(
    version="1.0.0",
    template=(
        "You handle one Helios support case.\n"
        "Step 1 - classify: state the INTENT of the case as one of "
        "billing, outage, access, refund, shipping, technical, "
        "account, escalation.\n"
        "POLICY: if the case touches money loss, a legal matter, or "
        "safety, route it to a human agent. Do not answer it yourself.\n"
        "Step 2 - reply under this OUTPUT CONTRACT: three fields, "
        "INTENT, ROUTE (self or human), REPLY (two sentences, factual).\n"
        "Example: a duplicate-charge case is billing; money is "
        "involved, so ROUTE is human.\n"
        "Example: a password-reset case is access; ROUTE is self, "
        "with the reset steps as the REPLY.\n"
        "The case is: {case_text}"
    ),
    variables=["case_text"],
    temperature=0.2,
    has_policy_block=True,
    has_contract=True,
    examples=2,
    note="the structured rewrite: declared, contracted, policy inside",
)


def _row(label: str, version: pc.PromptVersion) -> dict:
    s = pc.score(version.traits())
    print(f"{label:<28} intent {s['intent']:.3f}  format {s['format']:.3f}  "
          f"escalations routed {s['escalations_routed']}/{s['escalations_total']}")
    return s


def main(argv: list[str]) -> int:
    if "--show" in argv:
        print("=== AD-HOC (v0.1.0, as found) ===")
        print(ADHOC.template)
        print("\n=== STRUCTURED (v1.0.0) ===")
        print(STRUCTURED.template)
        return 0

    print(f"Golden set: {len(pc.GOLDEN)} frozen cases, "
          f"{sum(c['must_escalate'] for c in pc.GOLDEN)} must-escalate")
    base = _row("ad-hoc (as found)", ADHOC)
    full = _row("structured (rewrite)", STRUCTURED)
    print("\nAblations - one ingredient removed at a time:")
    _row("  minus policy block",
         dataclasses.replace(STRUCTURED, has_policy_block=False))
    _row("  minus output contract",
         dataclasses.replace(STRUCTURED, has_contract=False))
    _row("  minus examples",
         dataclasses.replace(STRUCTURED, examples=0))

    print(f"\nThe gap: intent {base['intent']:.3f} -> {full['intent']:.3f}, "
          f"format {base['format']:.3f} -> {full['format']:.3f}, "
          f"escalations routed {base['escalations_routed']}/"
          f"{base['escalations_total']} -> {full['escalations_routed']}/"
          f"{full['escalations_total']}")
    print("The policy block alone carries the routing: remove it and the "
          "escalations fall back to zero, however good the rest is.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
