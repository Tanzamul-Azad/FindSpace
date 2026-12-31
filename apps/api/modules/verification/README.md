# Module: verification

**Owns:** dated evidence per listing and the staff recheck window.

A listing has at most one positive check of each kind. A site visit, owner permission and on-site photos are required. Phone is a fourth, optional check. The oldest required date drives expiry. Future dates and checks at least 90 days old do not count. The 90-day interval is a proposed operational policy. Reconfirming vacancy on its separate 14-day clock cannot renew staff checks.

Use `record_check` or `replace_checks` to notify inventory and discovery. Rebuild projections after changing the evidence window. Use synthetic samples only for preview. Never infer live eligibility from a sample badge. See [the recheck procedure](../../../../docs/level-4.md#45--dated-checks-and-renewal).

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
