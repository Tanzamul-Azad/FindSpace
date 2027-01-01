# FindSpace implementation review · 1 January 2027

The 26 checks below cover the web app and Django API with synthetic local data. Keep standard listings free and optional promotion disabled until separately approved. Publishing code does not authorize enabling external services, taking money or opening the pilot.

## Performance and user experience

| Check | Disposition and evidence |
| --- | --- |
| 1. Shared cache | Keep Redis in production. `modules/discovery/cache.py` caps public freshness at 25 seconds and local midnight, varies by query and stage, and rotates the version on commit. Keep account data private. See `test_cache.py`. |
| 2. Search requests | Keep the 180 ms settling period and stale-request cancellation in `use-match-count.ts`. Applied filters submit explicitly. An additional timer would slow completed actions. |
| 3. Lazy loading | Keep deferred map and assistant code, responsive Next images and selective priority for above-the-fold photos. Verify the landing-to-assistant journey and phone navigation. |
| 4. Photo size | `prepare-photo.ts` bounds the long side at 2048 px and the upload at 5 MiB. Keep the server's metadata-stripped JPEG contract and Next's responsive AVIF/WebP delivery. |
| 5. Repeated queries | Changed the housing interest calculation. With 110 unavailable accounts and three active peers, the regression fixture measured four statements before and one after. The active-ID subquery stops counting at ten and preserves the privacy bands. See `modules/reputation/tests/test_needs.py`. [Django subquery expressions](https://docs.djangoproject.com/en/5.2/ref/models/expressions/#subquery-expressions). |
| 6. Compression | Keep Caddy zstd and gzip. Consider Brotli at an approved edge after measuring the remaining transfer cost. |
| 7. Loading feedback | Added a layout-sized skeleton and an accessible status to the gated housing form. Retain retry and existing listing placeholders. |
| 8. Optimistic updates | Keep per-account saved-place updates with rollback in `features/saved`. Keep authoritative confirmation for monetary changes. |
| 9. Layout stability | Keep fixed photo frames, responsive sizes and the smaller-image fallback in `listing-photo.tsx`. Reserve the request form's anchor during loading. |
| 10. Phone and tablet | Check horizontal overflow on sign-in at 360 and search at 390, 768, 1024 and 1440 CSS pixels across both languages. Check the challenge at 360 with a simulated widget. |
| 11. Empty states | Keep search suggestions, clear filters, saved-place navigation and retry actions. See the browser suites for search, account and workspace. |

## Infrastructure and security

| Check | Disposition and evidence |
| --- | --- |
| 12. Horizontal scaling | Keep shared sessions and rate state in Redis with database-backed sessions, PostgreSQL and workers. Before adding hosts, share media and coordinate one scheduler and backup writer. The current Compose setup targets one host. |
| 13. Bot checks | Added optional, server-verified Turnstile to code requests, password and Google sign-in starts, contact and advertising. See activation checks below. |
| 14. Sessions | Keep production Secure, HttpOnly, SameSite=Lax, host-prefixed session cookies with a 30-day configured age. The separate CSRF cookie is read by the client. |
| 15. Load balancing | Keep the current single-host proxy. Before adding backends, check readiness, trusted proxy hops, shared state and failover under load. |
| 16. Provider outages | Added provider-specific cooldowns alongside request timeouts. Three transient failures in a 60-second window open a 20-second pause. A single cache lease admits a recovery probe. This is best effort when Redis is unavailable. Never automatically replay a charge. |
| 17. Ownership | Keep account-scoped reads, staff permissions and stale-write checks. Exercise cross-account restrictions in the API suite. |
| 18. Credentials | Checked reachable Git additions for selected credential formats and sensitive paths. Pattern checks have limited coverage. Keep private values in deployment settings only. |
| 19. Server validation | Keep explicit serializers and ORM parameters. The new boundary endpoint accepts one screen enum and rejects extra fields. Human checks bind the server-configured hostname and operation. |
| 20. Passwords | Keep Argon2 first in base settings, with legacy upgrades on sign-in and lightweight hashing confined to tests. |
| 21. Abuse limits | Keep CSRF, address limits, OTP attempt limits and scoped writes. Browser failure signals have a separate allowance of three per minute. Challenge requests and their retries both consume the existing public form quota. |

## Data and operations

| Check | Disposition and evidence |
| --- | --- |
| 22. Backups | Keep the daily database and media jobs in `infra/deploy/backup.sh`. The previous local encrypted rehearsal checked 50 tables, 105 listings and a media canary. A live isolated restore remains an operator gate. See [release and recovery](release.md). |
| 23. Indexes | Retain the discovery filters, recency and price order indexes and the GIN feature index. No schema change was required for the bounded cohort count. Measure real query plans before adding write overhead. |
| 24. Pagination | Keep the 24-result default and documented hard cap of 100 in `modules/discovery/params.py` and `views.py`. The normal page fits the target range. |
| 25. CDN | Caddy sets immutable caching for versioned assets. Keep private and authenticated responses outside shared caches. CDN activation needs a selected provider, domain and cache rules. |
| 26. Errors | API failures log a reference, view class and error type. The browser boundary only reports search or page and stays usable if reporting fails. The API folds warnings per screen for 60 seconds. Forward these logs to the approved alert destination and verify delivery during release. [Logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html). |

## Optional human verification

Leave both `TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY` empty to keep the current flow with no challenge script. For an approved deployment, register the exact site hostname, verify the privacy notice and allow Cloudflare's script and frame in any edge policy. Keep the secret on the API only. Set both distinct keys and run Django system checks before starting traffic. [Cloudflare content security policy](https://developers.cloudflare.com/turnstile/reference/content-security-policy/).

On a challenge, the browser loads the widget on demand and resends the action once with the original idempotency key. CSRF and throttling run first. The API sends the token and secret to Siteverify before executing a write. Expired, malformed or mismatched results fail closed. Test cancel, retry, missing keys, action mismatch and provider outage in staging before activation. Clear both keys together to disable the integration. The local checks use simulated provider responses. [Server verification](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/) and [widget callbacks](https://developers.cloudflare.com/turnstile/get-started/client-side-rendering/widget-configurations/).
