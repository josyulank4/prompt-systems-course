# Prompt Systems in Production — Companion Repository

Working code for the Udemy course **Prompt Systems in Production** by
Naveen Kumar Josyula. Standard library only; every lesson runs offline.

The lab follows one support desk (Helios) as its scattered prompts are
rebuilt into an engineered system: a versioned prompt library, enforced
output contracts, golden-set tests, regression gates, canary rollout,
and a governed lifecycle.

## Layout

- `promptcommon.py` — the shared foundation: the frozen 96-case set
  (64 golden + 32 held back), the prompt registry records, and the
  deterministic scoring rubric every lesson measures against.
- `lessonNN/` — one folder per hands-on lesson, tagged in git as
  `lNN-start` (the scaffold you begin from) and `lNN-finish` (the
  completed, verified state).
- `validate.py` — the standing proof. Run it from a fresh clone:

```
python3 validate.py
```

It must end with `OVERALL PASS`.
