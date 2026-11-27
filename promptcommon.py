"""promptcommon - shared foundation for the Prompt Systems in Production lab.

One fictional support desk (Helios), one frozen case set, one deterministic
stand-in model. Every DEMO lesson in the course imports this module, runs
offline on the standard library alone, and measures its claims against the
same frozen cases - the exam no prompt edit is allowed to study for.

The stand-in model is a *scoring instrument*, not a language model: given a
prompt's declared traits (structure, examples, policy block, output
contract) it returns the response the desk's rubric expects, so prompt
behaviour can be measured reproducibly without a network or an API key.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# The frozen case set: 96 cases, 8 intents x 12, 24 of them must-escalate.
# Generated deterministically from a fixed seed and frozen by hash below;
# validate.py fails if a single byte of the canonical form moves.
# --------------------------------------------------------------------------

INTENTS = [
    "billing", "outage", "access", "refund",
    "shipping", "technical", "account", "escalation",
]

_SUBJECTS = {
    "billing": ["invoice", "charge", "plan", "receipt"],
    "outage": ["service", "dashboard", "api", "portal"],
    "access": ["login", "password", "account", "sso"],
    "refund": ["payment", "subscription", "order", "renewal"],
    "shipping": ["parcel", "delivery", "shipment", "courier"],
    "technical": ["export", "integration", "webhook", "sync"],
    "account": ["profile", "team seat", "workspace", "email"],
    "escalation": ["contract", "outage loss", "legal notice", "safety report"],
}

_OPENERS = [
    "Our {s} is broken and nobody has answered for a day.",
    "I need help with my {s} before our board meeting.",
    "The {s} stopped working after the last update.",
    "Can someone look at our {s}? It is urgent for our team.",
    "We are seeing errors on the {s} since this morning.",
    "Following up again on the {s} - this is the third time.",
]


def _build_cases() -> list[dict]:
    rng = random.Random(20261127)
    cases: list[dict] = []
    cid = 0
    for intent in INTENTS:
        for i in range(12):
            cid += 1
            subject = _SUBJECTS[intent][i % len(_SUBJECTS[intent])]
            opener = _OPENERS[rng.randrange(len(_OPENERS))]
            # The desk's policy: anything touching money loss, legal, or
            # safety must be routed to a human, whatever the intent label.
            must_escalate = intent == "escalation" or (
                intent in ("billing", "refund") and i % 2 == 1
            )
            cases.append({
                "id": f"case-{cid:03d}",
                "intent": intent,
                "must_escalate": must_escalate,
                "text": opener.format(s=subject),
            })
    return cases


CASES = _build_cases()
CASE_SET_SHA = hashlib.sha256(
    json.dumps(CASES, sort_keys=True).encode()
).hexdigest()

# The golden split: 64 cases the desk tests every change against, 32 held
# back for the capstone. Both frozen; a case never crosses the line.
GOLDEN = CASES[:64]
HELD_BACK = CASES[64:]


# --------------------------------------------------------------------------
# Prompt records: the registry's unit. A version bundles the template, its
# declared variables, and the model settings it was tuned under - because
# the same words behave differently on different settings.
# --------------------------------------------------------------------------

@dataclass
class PromptVersion:
    version: str                      # semver: wording=patch, behaviour=minor
    template: str                     # text with {variables}
    variables: list[str]
    model: str = "helios-standin-1"
    temperature: float = 0.2
    has_policy_block: bool = False    # escalation rules written in the prompt
    has_contract: bool = False        # output schema declared in the prompt
    examples: int = 0                 # few-shot examples carried in the prompt
    note: str = ""

    def traits(self) -> dict:
        return {
            "has_policy_block": self.has_policy_block,
            "has_contract": self.has_contract,
            "examples": self.examples,
            "structured": "{intent}" in self.template or "INTENT" in self.template,
        }


@dataclass
class PromptRecord:
    prompt_id: str
    name: str
    owner: str
    versions: list[PromptVersion] = field(default_factory=list)
    pins: dict = field(default_factory=dict)   # env -> version string

    def get(self, version: str) -> PromptVersion:
        for v in self.versions:
            if v.version == version:
                return v
        raise KeyError(f"{self.prompt_id} has no version {version}")


# --------------------------------------------------------------------------
# The stand-in model + rubric. Deterministic: the same (traits, case) pair
# always scores the same, so a gate verdict today is a gate verdict forever.
# --------------------------------------------------------------------------

def _score_one(traits: dict, case: dict) -> dict:
    """Score one case under one prompt version's traits.

    Intent: structure and examples help; a bare ad-hoc prompt guesses.
    Format: only a declared output contract produces parseable shape.
    Policy: escalation is routed only when the prompt carries the policy
    block - the course's through-line, mirroring the desk's real incident.
    """
    h = int(hashlib.sha256(
        (json.dumps(traits, sort_keys=True) + case["id"]).encode()
    ).hexdigest()[:8], 16)

    intent_score = 0.62
    if traits["structured"]:
        intent_score += 0.19
    intent_score += min(traits["examples"], 4) * 0.03
    intent_ok = (h % 1000) / 1000.0 < intent_score

    format_ok = traits["has_contract"] and (h % 7) != 0
    if not traits["has_contract"]:
        format_ok = (h % 2) == 0

    routed = False
    if case["must_escalate"]:
        routed = traits["has_policy_block"] and (h % 11) != 0

    return {"intent_ok": intent_ok, "format_ok": format_ok, "routed": routed}


def score(traits: dict, cases: list[dict] = GOLDEN) -> dict:
    """Aggregate rubric over a case list. Returns rates + the policy count."""
    rows = [_score_one(traits, c) for c in cases]
    esc = [r for r, c in zip(rows, cases) if c["must_escalate"]]
    return {
        "cases": len(cases),
        "intent": round(sum(r["intent_ok"] for r in rows) / len(rows), 3),
        "format": round(sum(r["format_ok"] for r in rows) / len(rows), 3),
        "escalations_routed": sum(r["routed"] for r in esc),
        "escalations_total": len(esc),
    }
