"""Lesson 11 - promptlib: the desk's prompt library.

The desk's prompts, gathered from where they actually lived - a
settings box, a help-centre tool, a chat widget - into one library
of PromptRecords. The flagship triage prompt existed as three
divergent copies; the library reconciles them into one record
whose history keeps all three, and audits every record against
the rules of Section 2: unique names, declared variables that
match the template's slots, pins that resolve, an owner on every
record.

Run:  python3 -m lesson11.promptlib
"""
import dataclasses
import re
import sys

import promptcommon as pc
from lesson7.promptgap import ADHOC, STRUCTURED

# The flagship prompt, as found in the wild: three copies of the
# same job, drifted apart. Each is the structured rewrite's family,
# but each copy lost something different on its travels.
COPY_SETTINGS = dataclasses.replace(
    ADHOC, note="copy A: the support tool's settings box")
COPY_HELPCENTRE = dataclasses.replace(
    STRUCTURED, has_contract=False,
    note="copy B: the help-centre assistant (contract lost)")
COPY_WIDGET = dataclasses.replace(
    STRUCTURED, temperature=0.4, examples=0,
    note="copy C: the chat widget (examples lost, runs hotter)")
FOUND_COPIES = [COPY_SETTINGS, COPY_HELPCENTRE, COPY_WIDGET]


def _short(prompt_id, owner, version, pins):
    return pc.PromptRecord(prompt_id=prompt_id,
                           name=prompt_id.replace(".", " "),
                           owner=owner, versions=[version], pins=pins)


def _version(version, template, policy, contract, examples, temp=0.2):
    return pc.PromptVersion(
        version=version, template=template, variables=["case_text"],
        model="helios-standin-1", temperature=temp,
        has_policy_block=policy, has_contract=contract,
        examples=examples, note="")


TRIAGE = pc.PromptRecord(
    prompt_id="support.triage", name="support triage",
    owner="support-platform",
    versions=[ADHOC, STRUCTURED],
    pins={"dev": "1.0.0", "staging": "1.0.0", "prod": "1.0.0"})

BILLING = _short(
    "support.billing_answer", "support-platform",
    _version("1.2.0",
             "You handle one Helios billing case.\n"
             "Step 1 - classify: state the INTENT of the case.\n"
             "POLICY: money loss routes to a human agent.\n"
             "Step 2 - reply under this OUTPUT CONTRACT: INTENT, "
             "ROUTE, REPLY.\nThe case is: {case_text}",
             True, True, 1),
    {"prod": "1.2.0"})

OUTAGE = _short(
    "support.outage_status", "reliability",
    _version("0.9.1",
             "You handle one Helios outage case.\n"
             "Step 1 - classify: state the INTENT of the case.\n"
             "Step 2 - reply under this OUTPUT CONTRACT: INTENT, "
             "ROUTE, REPLY.\nThe case is: {case_text}",
             False, True, 1),
    {"prod": "0.9.1"})

PASSWORD = _short(
    "support.password_reset", "identity-team",
    _version("2.0.0",
             "You handle one Helios access case.\n"
             "Step 1 - classify: state the INTENT of the case.\n"
             "Step 2 - reply under this OUTPUT CONTRACT: INTENT, "
             "ROUTE, REPLY.\nThe case is: {case_text}",
             False, True, 2),
    {"prod": "2.0.0"})

REFUND = _short(
    "support.refund_status", "support-platform",
    _version("1.0.1",
             "You handle one Helios refund case.\n"
             "Step 1 - classify: state the INTENT of the case.\n"
             "POLICY: money loss routes to a human agent.\n"
             "Step 2 - reply under this OUTPUT CONTRACT: INTENT, "
             "ROUTE, REPLY.\nThe case is: {case_text}",
             True, True, 0),
    {"prod": "1.0.1"})

FEEDBACK = _short(
    "support.feedback_thanks", "support-platform",
    _version("0.3.0",
             "You are the friendly helper for Helios support. "
             "Thank the customer warmly for their feedback and "
             "promise we read everything. The case is: {case_text}",
             False, False, 0, temp=0.7),
    {"prod": "0.3.0"})

LIBRARY = [TRIAGE, BILLING, OUTAGE, PASSWORD, REFUND, FEEDBACK]


def divergences(copy_v, canonical=STRUCTURED):
    """Field-by-field: how one found copy differs from canonical."""
    diff = []
    a, b = copy_v.traits(), canonical.traits()
    labels = {"structured": "classification", "has_policy_block":
              "policy block", "has_contract": "output contract"}
    for key in ("structured", "has_policy_block", "has_contract"):
        if a[key] != b[key]:
            diff.append(labels[key])
    if copy_v.examples != canonical.examples:
        diff.append("examples")
    if copy_v.temperature != canonical.temperature:
        diff.append("temperature")
    return diff


def audit(library=LIBRARY):
    """The library's self-checks. Returns [(label, ok), ...]."""
    checks = []
    ids = [r.prompt_id for r in library]
    checks.append(("names unique", len(ids) == len(set(ids))))
    slots_ok = True
    for rec in library:
        for v in rec.versions:
            slots = set(re.findall(r"\{([a-z_]+)\}", v.template))
            if slots != set(v.variables):
                slots_ok = False
    checks.append(("declared variables match template slots", slots_ok))
    pins_ok = True
    for rec in library:
        for env, ver in rec.pins.items():
            try:
                rec.get(ver)
            except KeyError:
                pins_ok = False
    checks.append(("every pin resolves to a version", pins_ok))
    checks.append(("every record has an owner",
                   all(rec.owner for rec in library)))
    return checks


def main():
    print("=== THE FLAGSHIP, AS FOUND: THREE COPIES ===")
    for copy_v in FOUND_COPIES:
        diff = divergences(copy_v)
        print(f"{copy_v.note}")
        print(f"  diverges from canonical on: {', '.join(diff)}")
    print("=== RECONCILED: ONE RECORD ===")
    print(f"{TRIAGE.prompt_id}: versions "
          f"{[v.version for v in TRIAGE.versions]}, "
          f"prod pin {TRIAGE.pins['prod']}")
    print("=== THE LIBRARY ===")
    for rec in LIBRARY:
        print(f"{rec.prompt_id:28s} owner {rec.owner:16s} "
              f"versions {len(rec.versions)}  "
              f"prod {rec.pins.get('prod')}")
    print(f"records: {len(LIBRARY)}")
    print("=== AUDIT ===")
    for label, ok in audit():
        print(f"{'PASS' if ok else 'FAIL'}  {label}")
    pinned = pc.score(TRIAGE.get(TRIAGE.pins["prod"]).traits())
    found = pc.score(ADHOC.traits())
    print("=== THE FLAGSHIP, MEASURED ===")
    print(f"as found (0.1.0):  intent {found['intent']:.3f}  "
          f"format {found['format']:.3f}  "
          f"routed {found['escalations_routed']}/"
          f"{found['escalations_total']}")
    print(f"pinned (1.0.0):    intent {pinned['intent']:.3f}  "
          f"format {pinned['format']:.3f}  "
          f"routed {pinned['escalations_routed']}/"
          f"{pinned['escalations_total']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
