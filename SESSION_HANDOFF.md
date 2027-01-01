# FindSpace · 1 January 2027 · local pre-launch review

## Publication review · 1 January 2027

The owner authorized publishing accumulated work to main after the [selective 26-point review](docs/runbooks/26-fixes.md). Earlier source publication holds below describe past sessions. This does not authorize deployment or live provider changes. Keep both Turnstile settings empty until approved. Keep the existing launch checklist.

Local synthetic verification covered 731 API tests, 168 web tests, 15 language checks, 3 monitoring tests, schema generation, migration consistency, static analysis, production build and five viewport widths. Of 256 desktop and phone cases, 22 were excluded by their project conditions. The first parallel run had 232 passes and two 12-second assertion timeouts during assistant loading and the second photo upload. Both complete journeys passed in one worker with unchanged assertions. The assistant case also passed three consecutive repeats. The optional external verification service was simulated. Recheck hosted CI and release gates separately.

## Level 5 and 6 · 1 January 2027 · local continuation

**Confirmed.** Preserve the earlier work below. Continue on `feat/launch-rehearsal-and-expansion` from 39a0530. Prepare tasks 49–60 for a real pilot without publishing or charging. No push, production migration or provider activation authorized in this cycle. Standard listing remains free. The only optional checkout is approved promotion. Earlier branch and release states are historical.

- See [decision gates](docs/runbooks/levels-5-6.md) for owner, data, operational and acceptance requirements. Stack remains Next.js, TypeScript and Zod, Django/DRF, PostgreSQL/PostGIS, Redis and Celery. Check migrations, apply reputation 0002 only in authorized environments and roll compatible workers out before API callers.
- 49–56. `infra/deploy` guards stage, hostname and fresh credential generation. Typed monitoring checks six routes. Identity, authority, notifications and commerce now check provider settings, retries, ownership and settlement. Run audit_retention, checkout_health and audit_listings against the intended database. Release readiness requires backup evidence on live. 105 samples, zero real homes in the rehearsal. Do not count sample data.
- 57–60. See discovery/insights.py, discovery/services.py and geo/observations.py. Read-only market_insights and commute_window use separate populations and evidence floors. Ranking is an operator evaluation. No prediction or live traffic. The public summary reuses one ranked CTE. The signed-in account preview uses the housing-needs contracts, CSRF and idempotency, server-side opt-ins, stale-write checks, expiry and account deletion. The API requires dev DEBUG, preview stage and HOUSING_NEEDS_PREVIEW=true. Set the same flag on the web runtime and Playwright when testing. App associations require approved live identities. Keep public reviews and contact exchange off.
- **Verified locally.** Ruff format and lint, mypy, Django checks, migration drift, OpenAPI validation and all 713 API tests passed. 166 web and 15 i18n tests, TypeScript, ESLint and Next production build passed. In preview a cold desktop assistant open timed out once. The same test passed 3/3 independently. Fresh isolated browser suite 232 passed, 22 device-specific exclusions. Then a focused test reproduced a missed suggestion behind 24 ineligible homes. The fix applies eligibility before limiting to six IDs. Reran the full backend and both housing browser flows on both devices (4 passed). Two local 100k repeats recorded p50 424/421 ms but p95 1415/424 ms. Investigate variance under controlled staging load.
- **Evidence limits.** Synthetic encrypted restore matched 50 table counts and a media canary. No remote failover tested. No new production dependencies. The existing security.W021 preload exception remains. All test services were stopped. Local-only operator evidence is in the 1 January workspace under checks. The Bengali worksheet has 102 work packages across 12 parent tasks.
- **Inferred.** Resource contention during simultaneous tooling may explain that timeout. No causal measurement. **Unknown.** Live DNS, provider acceptance, incident routing, recovery objectives, counsel approval, field stock, Android hardware results, ML data rights, store and city approvals. Next review the gates and the measured tail latency. Do not release without separate approval.

## Current re-audit · 1 January 2027

The previous search-map and pre-launch batch was merged in PR 16. This local review starts at `6b1452f` on `perf/verified-search-and-delivery`. Earlier branch and publishing notes below are historical. No remote push, deployment, real messages, payment activation or production migration for this batch.

- Keep Python and Django, PostgreSQL with PostGIS, and the existing TypeScript stack. Review query plans and collected timings before introducing another runtime. A new test checks static imports of other modules' models.
- Equivalent public search inputs reuse answers. Page limits, date, stage, mutation version and expiry still constrain freshness. Empty searches avoid ranking and out-of-range pages avoid the card read. A reference matrix compares 192 filter combinations, including ordering, unknown bills, cursor paging, relaxed counts and map anchors.
- Durable match jobs recheck active account, route, alert version, channel, current filter and public eligibility. A pending singleton can retain multiple sources. Owner reminders create links only at delivery. Follow the [worker compatibility checklist](docs/runbooks/release.md#notification-worker-compatibility) before rollout. This does not migrate legacy queued bodies. The active alert batch is bounded to 50, with at most three named homes.
- Pilot search counts cover seven Dhaka dates. Assistant imports run together on explicit interest, honor lite mode and wait for session startup before posting. Superseded questions are dropped. The save-on-return browser check follows the chosen home through reordering and reload.
- See [status](docs/STATUS.md) for results and remaining gates. The standalone Bengali report is FindSpace-Deep-Audit.html in the local 2027-01-01/files-pasted-by-the-user-master workspace. Its 619 app descriptions and 100 criteria are a keyword comparison with proposed acceptance checks. No app-store data is part of the release.

## Prior scope and continuity (historical)

Continue the bilingual Dhaka rental marketplace on `feat/search-map-handle`. The checkout is named RentHome. The prior map changes end at `00ce067`. The historical notes below cover Level 4 and previous merges. The current instructions keep this branch local until a new explicit request to publish. Preserve uncommitted work. No checkout activation, external AI activation, live contact, live data migration or public deployment.

The goal before Levels 5 and 6 is to review the technical stack and then improve useful rental workflows based on evidence. The first 20 local commits through `6ab05b6` cover both phases. See [status](docs/STATUS.md), [the deployment runbook](docs/runbooks/release.md) and [the free-listing policy](docs/adr/0023-free-listings.md). The separate Bengali audit is in this workstation’s 2026-12-31/new-chat workspace as FindSpace-Audit.html. It indexes public descriptions of 619 apps. Keyword matches are leads, not independently tested workflows.

- Next.js 16.5.3 and React 19 on Node 24, TypeScript contracts in packages/contracts, localized UI in packages/i18n. Python 3.13, Django 5.2 LTS, DRF and Psycopg 3.3.11. PostgreSQL 16.16 with PostGIS 3.7 was exercised separately from the existing Windows data folder. The standard launcher honors the selected uv environment. An existing PostgreSQL installation does not update itself.
- Public search reads only discovery’s allowlisted projection. Shared results are stage-specific, with browser freshness capped by the remaining TTL. Common migration 0004 indexes pending job age. Deployment checks cover sign-in configuration and origin consistency. Keep monitoring distinct from product analytics.
- Per-search delivery flows from account/alerts-section.tsx through saved/me-api.ts and PUT /v1/me/alerts/{id} to discovery/renter_views.py and renter.py. Auth, CSRF, idempotency, account filtering, a version and row locking protect updates. Apply discovery migration 0010 before API and workers, then web. Pausing for 7 or 30 days preserves matches. Zero resumes. Already queued notifications can still arrive. Never roll back to a sender that ignores active pauses.
- The comparison uses existing cost inputs. It adds the advance once, respects minimum stay and compares commutes by mode and destination. Messaging distinguishes map directions from requests for codes. Repeated vacancy reminders avoid checking completed handoffs. The pilot supply metric excludes sample listings.
- Final evidence covers 561 API tests on a dedicated disposable test cluster, 156 web tests, 15 language tests, 228 applicable Chrome cases plus 22 layout exclusions, a production web build, lint, types, migration and schema checks, 24 language/viewport checks and a same-host sample database restore. All 228 applicable cases passed again on the restored PostgreSQL 16.16 database. The benchmark added three passing opt-in scale tests. The normal storage sync mode remains on for the preview and restore. The full API run used an isolated disposable cluster with disk sync disabled for test table resets.

## Prior continuation point (historical)

The local implementation, recovery exercise and regression review are complete. The preview returned 105 samples and successful responses for both languages, saved places, comparison, listing detail, readiness and health. The browser test copy is separate from the clean preview. The working database and the prior Level 4 work remain untouched. No remote mutation.

Next, use the [release checks](docs/runbooks/release.md#database-and-application-preflight) in an authorized staging environment with Docker, Redis, workers and separate recovery media. Compare local [search checks](apps/api/modules/discovery/README.md#measuring-search) to concurrent staging traffic. Check ESLint plugin peer support when refreshing dependencies. The release restrictions and commercial choices below remain in force.

**Judgment.** Continue with the supported stack. A full language rewrite has no measured benefit here. Suggested product priorities in the report are recommendations. They do not replace business approvals.

**Unknowns.** Live data quality, exact demand, provider delivery, pricing, independent backup restoration, mobile hardware performance and production load remain unverified. Local preview uses synthetic data and local delivery. An optional external service being configured does not establish its real behaviour.

---

## Level 4 follow-up · 31 December 2026

### Previous checkpoint

The [status report](docs/STATUS.md) and [acceptance review](docs/level-4.md#release-review--31-december-2026) supersede the earlier checkpoint below. Work on `feat/search-map-handle` starts from `998c02a`. The search split and Level 4 review are local. Do not publish until requested. Apply the additive commerce 0005 migration for monthly Pro activity before new preference writes. External services remain disabled.

## Prior follow-up context

The Dhaka rental marketplace uses Next.js, Django REST, PostgreSQL/PostGIS and background workers. Preserve dated evidence, listing privacy, full costs and both languages. [Level 4 decisions](docs/level-4.md) and [ADR 0023](docs/adr/0023-free-listings.md) apply. The accepted base is main 8fe3f21, PR #13. Follow-up branch feat/product-refinements. The goal is to refine the existing product from pricing and verification through owner tools, advertising, branding and guided assistant answers.

Standard posting always stays free. Only additional highlighted reach is a potential paid service. No live checkout, subscription, ad publication, provider activation or deployment is part of this work. Price proposals, the 90-day staff renewal interval, final creative and launch terms still need approval.

## Recovered checkpoint (historical)

At b797765, 13 milestones were committed. Five changed files and two untracked files contained a partial owner CSV export, Boost copy and an assistant design note. No staged changes. Never discard these during recovery. The earlier targeted runs recorded 21 commerce tests, 12 verification/desk tests, 45 trust tests, 101 assistant tests, 8 owner tests and 7 pricing/brand tests. Those runs covered different intermediate trees and are not a final suite total.

The recovery plan was to continue by wiring renewal warnings to commerce, finishing the local portfolio export and Pro benefits, connecting advertising briefs to the existing review queue and completing live-card comparison in the assistant. The following work supersedes that plan.

The choices above extend the current design. The supported preview media formats and future commercial benefits are recommendations. Competitor internals and actual buyer demand are unknown.

## Implementation after recovery

- **41–42**. Free publication and organic ranking stay independent. In `commerce/promotion.py`, the owner overview returns renewal needs by duration. Recheck visibility and both deadlines under lock before checkout. The workspace separates saving from paying. A full local exposure history pauses further promotion until a slot expires.
- **43**. The free `workspace/portfolio*.ts*` report joins the signed-in owner's inventory to existing 30-day aggregates, orders by urgency or demand, weights replies and exports only filtered public labels and counts locally. Missing activity stays distinct from zero. Scheduled reporting, credits and professionally printed boards remain ideas for Pro. Only interest is recorded.
- **44**. `help/advertising-form.tsx` submits a written creative brief through `trust/sponsorship.py` to the existing question queue. Images and videos stay on the device. `desk/question-case.tsx` separates screening from quoting. Account and email self-review checks and a review acknowledgement guard the staff decision. Before any rollout apply `trust.0005_creative_brief` to accept the optional metadata. Existing questions need no backfill.
- **45–46**. `inventory/review.py` versions evidence changes. The desk shows which required checks remain. Staff and vacancy deadlines are independent. The two languages share the same dated-evidence promise across footers. Existing SVG art, spacing and colours are covered by regression tests.
- **47–48**. Use the protected main workflow and preserve individual commits. In `ai/rules.py` and `features/assistant`, comparisons retrieve current public cards in one ordered lookup. Preserve ambiguous follow-up intent and identify missing costs or withdrawn listings. Keep production answers local.

## Verification and next steps

Use only synthetic data for release rehearsals. Python lint, types, Django checks, migration drift, OpenAPI validation and 488 API tests passed. A repeat run exposed a missing geography seed after transaction cleanup. The fixture now restores it and the suite also passed against a reused test database. Workspace types, lint, 151 web tests, 15 language tests and the production build passed.

The production build passed 222 applicable Chrome cases together and the additional quote-review test on desktop and phone, for 224 passes across runs. The 20 existing device exclusions are unchanged. The first browser run exposed a non-unique Insights selector and failures under load. The corrected selector, explicit motion-capable desktop setup and a clean two-worker run covered all affected flows. Reviewed nine surfaces in English and Bangla at 390, 768, 1024 and 1440 px. Browser emulation does not establish physical-device performance.

**Continuation point**. [PR #14](https://github.com/Tanzamul-Azad/FindSpace/pull/14) merged as 0d054cb with all checks passing. The main run passed after one retry on alert delivery. The outbox drains every five seconds, which was also the full assertion timeout. The follow-up allows two cycles plus read time for this assertion only, still requiring the approved listing ID. Local eager delivery does not simulate the queue. Check the follow-up CI run for worker coverage. For a future release, run the schema migration in staging, verify the review queue against legacy and structured cases and exercise renewal near both deadlines.

The supported placements, media limits and proposed benefits are implementation choices, pending business approval. Unknowns include demand, unit economics, actual media rights, production delivery performance and physical device behaviour. Review the [commercial gates](docs/level-4.md) before any sale. Do not activate a provider, bill, publish or deploy as a side effect of merging.
