# Module: geo

**Owns:** divisions, districts, thanas, areas, polygons, bn/en/transliterated synonyms.
**Phase:** MVP.

**Built (13 Dec 2026):** `Area` and `Block` (approximate centre point) as data migrations: 21 areas and 56 blocks across Dhaka (ADR 0015), kept equal to `packages/contracts/src/areas.ts` by a test; `services.areas()`, `block()`, `area_slugs()`; `GET /v1/areas` with rough travel times to 12 places people commute to (`travel.py`).

Seeded from census boundaries and OSM. Public maps show an approximate area circle, never a precise pin.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.

### Checking a commute window offline

From `apps/api`, pipe an approved, de-identified JSONL batch into this operator-only command. Use one block, destination and travel mode per batch. Monday is 0 and the hour is local Dhaka time.

```sh
python manage.py commute_window --block east-rampura --to ewu --mode walk --weekday 0 --hour 9 < route.jsonl
```

Each line must contain exactly these fields. This example illustrates the format only.

```json
{"block":"east-rampura","to":"ewu","mode":"walk","observed_at":"2026-12-28T09:00:00+06:00","minutes":15}
```

Supply an offset-aware departure timestamp and a duration of 1–360 whole minutes. Limits are 2,000 records and 512 characters per line including its newline. Mixed routes, unknown fields, duplicate keys, future timestamps and invalid lines reject the batch without echoing the record. No input is saved.

The last eight weeks contribute one median per matching date. With four or more dates the result is the median of those medians, rounded to five minutes. Otherwise the result is the existing daytime approximation for the same mode, or null. An empty stream tests that fallback. This evaluates historical observations only. It cannot verify data provenance or provide live traffic. No routing provider, public travel estimates or measured listing times are changed.
