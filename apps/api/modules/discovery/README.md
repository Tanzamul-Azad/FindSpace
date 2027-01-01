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

The summary reuses the ORM's public filters and sends all values as parameters. A PostgreSQL CTE ranks six public columns once. Per-block aggregation chooses the lowest total, then a known cost at that price, then the earliest feed position. The join uses this unique position. This keeps the map in feed order while avoiding another full sort. Empty results skip the marker query. The two statements use the same database alias and cutoff time.

### Internal market and ranking checks

Run from `apps/api` with operator access to an approved database. These JSON diagnostics read the current projection on the primary. They do not change public ordering, collect preferences, train a model or take action on a listing. Use `--samples-only` in preview to inspect synthetic inventory separately. The default excludes sample IDs at every stage.

```sh
python manage.py market_insights
python manage.py market_insights --area rampura --category flat --family --near ewu --budget 25000 --require lift --prefer wifi --limit 5
python manage.py market_insights --target PUBLIC_LISTING_ID
```

- **Coverage** includes empty area/type pairs, represented blocks and explicitly family-suitable flats. Compare registered block counts with those estimated within 30 minutes of any known landmark. Zero nearby blocks flags a gap to investigate before expanding into a new city. New markets still need local landmark data, verified supply and approval.
- **Asking costs** describe the current area/type inventory before any personal filters. The middle half and median are interpolated PostgreSQL percentiles rounded to Tk 100. They need at least 30 complete monthly totals from at least five listers, or a higher configured `RENT_GUIDE_MIN`. There is no city fallback. These are current asking totals including charges and utility estimates. They cannot establish signed rents, fairness, historic trends or future prices.
- **Matches** require an area and category. Budget excludes partial totals, `--near` uses the search travel ceiling, `--by YYYY-MM-DD` limits move-in date and `--family` requires an explicit family tag on a flat. Repeat `--require` for mandatory features and `--prefer` for optional ones. Each distinct preference earns four points. Confirmation within 72 hours, complete cost and reported replies within a day each earn one. Ties use newest confirmation then public ID. Suggestions show the count retaining each unselected feature only when at least two eligible places remain and the choice narrows results. No suggestion changes the filters.
- **Manual review** excludes all the target lister's homes from comparables. A shared cover URL across different accounts or a full monthly total more than 1.5 interquartile ranges below the lower quartile (positive spread only) merits a context check. A shared building or a smaller room can explain either signal. Never infer misconduct from this output.

The opt-in synthetic scale check above also exercises the bounded top five and feature counts in two database statements per size. Treat operator timings as local measurements only.
