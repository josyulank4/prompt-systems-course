"""Lesson 15 - Version the Library, Pin the Release (promptver).

The library from Lesson 11 gains its deployment machinery:
candidate versions, environment pins moved on evidence, named
releases (a snapshot of every production pin), a pin log that
attributes every move, and the one-operation rollback the desk
never had in the Lesson 6 incident.

The story, measured end to end on the frozen golden set:
- candidate 1.1.0 (five worked examples) trades a small format
  dip for a large intent gain with routing intact, and is
  promoted dev -> staging -> prod on that evidence;
- release R2 is snapshotted;
- a hurried 1.2.0 "warmth refactor" is pinned straight to prod
  and silently kills escalation routing (0/12);
- restoring release R2 puts 1.1.0 back in one operation.
"""

import copy
import sys

sys.path.insert(0, __file__.rsplit("/", 2)[0])

import promptcommon as pc
from lesson7.promptgap import STRUCTURED
from lesson11.promptlib import LIBRARY

# --- candidates -----------------------------------------------------
# 1.1.0: a minor - same contract, five worked examples. The
# rubric's honest trade: intent up sharply, format dips a
# little, routing (the safety line) untouched.
CANDIDATE_110 = copy.deepcopy(STRUCTURED)
CANDIDATE_110.version = "1.1.0"
CANDIDATE_110.examples = 5
CANDIDATE_110.note = "candidate: five worked examples"

# 1.2.0: the hurried warmth refactor - the policy block quietly
# dropped. Intent still looks respectable; routing is dead.
BROKEN_120 = copy.deepcopy(STRUCTURED)
BROKEN_120.version = "1.2.0"
BROKEN_120.has_policy_block = False
BROKEN_120.note = "warmth refactor (policy block dropped)"


def measured(version):
    s = pc.score(version.traits())
    return s["intent"], s["format"], (
        s["escalations_routed"], s["escalations_total"])


def fmt(version):
    i, f, (r, t) = measured(version)
    return f"intent {i:.3f}  format {f:.3f}  routed {r}/{t}"


# --- pin machinery --------------------------------------------------
PIN_LOG = []


def set_pin(record, env, version, by, reason):
    if record.get(version) is None:
        raise KeyError(f"{record.prompt_id} has no version {version}")
    old = record.pins[env]
    record.pins[env] = version
    PIN_LOG.append(
        f"{record.prompt_id} {env}: {old} -> {version} "
        f"(by {by}: {reason})")
    return old


def snapshot_release(library, name):
    pins = {r.prompt_id: r.pins["prod"] for r in library}
    return {"name": name, "pins": pins}


def restore_release(library, release, by="on-call"):
    moved = []
    for record in library:
        want = release["pins"][record.prompt_id]
        if record.pins["prod"] != want:
            set_pin(record, "prod", want, by,
                    f"rollback to release {release['name']}")
            moved.append(record.prompt_id)
    return moved


def show_release(release):
    pins = ", ".join(f"{k.split('.')[-1]} {v}"
                     for k, v in release["pins"].items())
    print(f"release {release['name']}: {pins}")


def main():
    library = copy.deepcopy(LIBRARY)
    triage = library[0]
    assert triage.prompt_id == "support.triage"

    print("=== THE LIBRARY, AS RELEASED ===")
    r1 = snapshot_release(library, "R1")
    show_release(r1)
    print(f"prod flagship (1.0.0):  {fmt(triage.get('1.0.0'))}")

    print()
    print("=== A CANDIDATE ARRIVES: 1.1.0 ===")
    triage.versions.append(CANDIDATE_110)
    print(f"candidate 1.1.0:        {fmt(CANDIDATE_110)}")
    print(f"pinned    1.0.0:        {fmt(triage.get('1.0.0'))}")
    print("verdict: intent +0.078, format -0.047, routing held "
          "at 12/12")
    print("a trade, judged on the whole line - promote, and log "
          "the dip")

    print()
    print("=== PROMOTION, ENVIRONMENT BY ENVIRONMENT ===")
    set_pin(triage, "dev", "1.1.0", "support-platform",
            "intent up, routing held, format dip logged")
    set_pin(triage, "staging", "1.1.0", "support-platform",
            "staging soak: format dip confirmed, accepted")
    set_pin(triage, "prod", "1.1.0", "support-platform",
            "release R2")
    r2 = snapshot_release(library, "R2")
    show_release(r2)

    print()
    print("=== THE INCIDENT: A HURRIED PIN ===")
    triage.versions.append(BROKEN_120)
    set_pin(triage, "prod", "1.2.0", "a hurry",
            "warmth refactor, straight to prod, no staging")
    print(f"prod now serves 1.2.0:  {fmt(triage.get('1.2.0'))}")
    print("ALARM: escalations routed 0/12 in production")

    print()
    print("=== THE ROLLBACK THE DESK NEVER HAD ===")
    moved = restore_release(library, r2)
    print(f"restored release R2; pins moved back: {moved}")
    print(f"prod flagship (1.1.0):  {fmt(triage.get('1.1.0'))}")
    print("routing restored: 12/12")

    print()
    print("=== THE PIN LOG ===")
    for line in PIN_LOG:
        print(" ", line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
