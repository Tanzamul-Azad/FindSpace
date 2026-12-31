# Module: discovery

**Owns:** search, ranking, saved searches, alerts.
**Phase:** MVP.

**Built (13 Dec 2026):** the `discoverable_units` table, refreshed in the same transaction by inventory and verification events, `GET /v1/listings` (filters, budget lower bounds, sort, paging), `/v1/listings/summary` and `/v1/listings/count` (the filter sheet asks as its choices change). The web's search page reads all three. Also `/v1/listings/{id}` and `/v1/listings/details` (the public detail, stored in the projection with the lister's first name from identity), saved places (`/v1/me/saved`) and vacancy alerts (`/v1/me/alerts`: sent when a place opens, or once a day by the `send_alerts` job; what they found stays new until `PUT …/seen`).

**Added (25 Dec 2026):** `/v1/describe-search` turns a sentence in Bangla, Banglish or English into filters (`describe.py`), the `near` filter uses travel times, and `/v1/rent-guide` gives the usual range for a type of place (ADR 0016).

The results page defaults to 24. A card carries its move-in date and the travel source and mode. `by=now` ends today in Dhaka. The summary separates today, the following seven days and later. A private `POST /v1/describe-search` accepts words in the body. A separate `POST /v1/search-impressions` counts a visible filtered result. Neither endpoint needs private words in the URL. Current alert matches are indexed by subscription and listing.

### Saved alerts

PUT /v1/me/alerts/{id} accepts integer days (0, 7 or 30) and expectedVersion with the usual idempotency key. Reuse a key for the same retry. A stale version returns 409. Another account sees 404. Changing the same normalized search retains its pause. The periodic job verifies delivery eligibility before fetching candidates and again under lock. It evaluates matches against the primary. The instant opening path also checks a pause before handoff. This changes future handoffs only.

### Measuring search

From apps/api run `python -m pytest -s modules/discovery/tests/benchmark_search.py` explicitly against a dedicated local pytest database. This opt-in check amplifies four synthetic rows to 1k, 10k and 100k in a PostgreSQL temporary table, warms each query and checks totals, markers, two SQL statements and stable results across 20 runs. Timings are diagnostic. The automated suite separately enforces query counts without a hardware-dependent time threshold. The operational inventory command is documented in the [release runbook](../../../../docs/runbooks/release.md).

Reads only the public projection (`discoverable_units`). Ranking rules are transparent.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
