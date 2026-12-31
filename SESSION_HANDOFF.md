# FindSpace · Level 4 follow-up · 31 December 2026

## Latest local checkpoint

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
