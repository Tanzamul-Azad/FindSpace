# Module: trust

**Owns:** reports, cases, sanctions, appeals, listing review and business proposals.
**Phase:** MVP.

**Built (14 Dec 2026):** `POST /v1/reports` (anyone, one per Idempotency-Key) files a `Report` with a reference people can quote. Staff decide it with a note in the console; the decision time is recorded.

**Added (25 Dec 2026):** the review desk (`/v1/staff/places`, `desk.py`): the queue with what the system noticed (reused photos, a total far from similar places), decisions, dated checks. Questions from the help page (`/v1/questions`) are answered there and deleted 180 days later. `/v1/staff/directory` finds any place, and `take-down` removes one from search with a note its owner reads (ADR 0017).

**Business proposals (31 Dec 2026)** enter the private question queue through `POST /v1/advertising-proposals`. Migration `0005_creative_brief` adds a nullable field for validated text and metadata. Older questions remain readable. [Creative rules and placement limits](../../../../docs/level-4.md#44--business-sponsorship) apply. Only the optional local browser preview uses the file itself.

The desk identifies a case by reference. Staff cannot screen a proposal matching their account or email. A quote for a structured brief requires a fresh review acknowledgement. The decision and answer are recorded together. A quote opens a discussion and grants no publication or billing rights.

**Listing checks** and verdicts use the listing version. After a conflict refresh the case and inspect the current evidence. Never retry with a newer version automatically.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
