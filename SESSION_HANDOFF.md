# FindSpace · Level 4 follow-up · 31 December 2026

## Confirmed context

The Dhaka rental marketplace uses Next.js, Django REST, PostgreSQL/PostGIS and background workers. Preserve dated evidence, listing privacy, full costs and both languages. [Level 4 decisions](docs/level-4.md) and [ADR 0023](docs/adr/0023-free-listings.md) apply. The accepted base is main 8fe3f21, PR #13. Follow-up branch feat/product-refinements. The goal is to refine the existing product from pricing and verification through owner tools, advertising, branding and guided assistant answers.

Standard posting always stays free. Only additional highlighted reach is a potential paid service. No live checkout, subscription, ad publication, provider activation or deployment is part of this work. Price proposals, the 90-day staff renewal interval, final creative and launch terms still need approval.

## Recovered checkpoint

At b797765, 13 milestones were committed. Five changed files and two untracked files contained a partial owner CSV export, Boost copy and an assistant design note. No staged changes. Never discard these during recovery. The earlier targeted runs recorded 21 commerce tests, 12 verification/desk tests, 45 trust tests, 101 assistant tests, 8 owner tests and 7 pricing/brand tests. Those runs covered different intermediate trees and are not a final suite total.

Continue by wiring renewal warnings to commerce, finishing the local portfolio export and Pro benefits, connecting advertising briefs to the existing review queue and completing live-card comparison in the assistant. Verify current data on all reads and at the start of checkout. Keep optional creative files in the submitting browser. Run lint, types, migration and schema validation, production build, isolated API and bilingual browser checks before a protected merge. Use synthetic data only.

The choices above extend the current design. The supported preview media formats and future commercial benefits are recommendations. Competitor internals and actual buyer demand are unknown.
