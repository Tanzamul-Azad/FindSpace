# FindSpace product decisions 41–48

Research reviewed 31 December 2026. Source links sit next to the observation. Public pages show product choices and provider interfaces. No access to competitors’ private dashboards, contracts, profitability or conversion data is assumed. Recommendations below are FindSpace decisions. Prices in taka are proposals unless explicitly confirmed. Each section gives its release checks, constraints and follow-up.

## 41 · Free publication

**Confirmed** by the owner of this task in [ADR 0023](adr/0023-free-listings.md). Previously the landing page said free while approval could create a ৳299 obligation. The public [Bikroy FAQ](https://bikroy.com/faq/106) illustrates category limits. [BariViews for owners](https://bariviews.com/en/for-owners) is a local free entry example. [Zillow’s rental terms](https://www.zillow.com/renter-hub/terms/Rental-User-Terms) separate basic posting from premium exposure. Adopt that separation. A fee per vacancy or a free quota would penalise returning owners and reduce inventory before we have evidence of demand. Spam belongs in moderation.

| Area | Rule and acceptance check |
| --- | --- |
| Visitors, renters | Browse, filter, save and message under existing sign-in rules. No charge, rent collection or referral payment. |
| Individual, multi-home, representative | Same zero cost per home, including edits, rejection, resubmission, re-letting and withdrawal. Keep representative consent separate. |
| Trial, grandfathering, lifecycle | No trial, quota, card, automatic renewal, arrears or backbilling. Changing stage or gateway date cannot create an obligation. |
| Quality | Review, evidence, moderation, current vacancy and authority still gate distribution. A historical refund cannot hide a home. |
| Receipts | Only the payer sees prior receipts. Suppress uncollected dues. Preserve pending reconciliation and provider refunds. Never fabricate a zero-value ledger sale. |
| Support | Look up a reference with the payer. Escalate a disputed debit, preserve the statement, reconcile with the provider, and record one offset. No staff edits to gateway receipts. |
| Consistency | Approval and discovery have no fee dependency. The public contract, both translations, assistant, Help, About and terms agree. Exercise live settings, foreign account, wrong amount, repeated payment status and refund in commerce/test_checkout and landing/pricing.test. |
| Rollout | Before migration stop any old starts. Reconcile in-flight references. Rebuild existing search rows if needed. Never roll back to a version that demands payment. |

### Financial and release controls across 41–44

- [SSLCOMMERZ IPN](https://developer.sslcommerz.com/doc/v4/ipn.html) and [Stripe checkout fulfilment](https://docs.stripe.com/payments/checkout/fulfillment) inform server validation and safe retries. Only authenticated reconciliation proves settlement. Redirects, screenshots, email, a staff ledger entry and an interest form are insufficient. The current adapter is a contract for tests, not either provider’s live integration.
- Require a stable order ID, immutable BDT amount and plan/version, one settlement per provider reference, no client total, no card data or secret logs. Quarantine mismatches for manual comparison with the settlement report. Never retry a debit under a new key on a timeout. Reconcile pending and paid separately. [Stripe refunds](https://docs.stripe.com/refunds) illustrate why a request is distinct from a completed return. Full verified refund reverses income once. Partial refunds, chargebacks, provider costs and tax invoices require an approved accounting workflow before launch.
- No unapproved bundles, coupon stacking, trials, volume pricing, auction, wallet, commissions, referral incentives, price discrimination or silent renewal. Compare gross paid orders, settlement net, refunds and the immutable monthly export daily by reference. Reconcile differences before close. Separate staff entry, reversal permissions and independent finance review.
- Model monthly contribution as collected promotion revenue less refunds, gateway fees, applicable tax, incremental support and serving costs. Subtract visits, moderation, SMS, hosting and other fixed costs to test sustainability. Break-even orders equal fixed cost divided by positive net contribution per order, rounded up. Measure active eligible inventory, opt-in share, settled conversion, cancellations and contact quality by cohort. No invented traffic or willingness-to-pay estimate.
- **Open before sale**. Review [Bangladesh Bank payment systems](https://www.bb.org.bd/en/index.php/financialsystems/paysystems), [digital commerce gazette](https://www.dpp.gov.bd/upload_file/gazettes/40432_35501.pdf), [consumer advertising rules](https://bdlaws.minlaw.gov.bd/act-1014/section-39152.html) and [NBR VAT sources](https://nbr.gov.bd/regulations/acts/vat-acts/eng/contents/eng) with local counsel and finance. Confirm licensed provider, total including taxes, cancellation deadline, non-delivery remedy, dispute SLA, retention, receipts and refund route in both languages. No legal or tax conclusion is implied. Run sandbox outage, replay, refund and end-of-day settlement drills before enabling payments.

## 42 · Optional Boost

**Confirmed** paid, repeated, highlighted exposure to relevant searches. **Provisional** durations, amounts and frequency. [Bikroy premium services](https://bikroy.com/faq/109) distinguishes top placements and boosts. [Zillow Rental Manager](https://www.zillow.com/rental-manager/post-a-listing/) shows an optional upgrade alongside a free listing. [Google Ads frequency controls](https://support.google.com/google-ads/answer/6034106?hl=en) motivate limiting repetition. [Housing targeting guidance](https://support.google.com/adspolicy/answer/16701755?hl=en) is a design reference, not Bangladesh law. Use current search context without advertiser-selected personal attributes, inferred identity, pixel tracking or cross-site profiling.

| Check | Behaviour |
| --- | --- |
| Offer economics | Retain the existing trial quotes, ৳200 for 72 hours (৳66.67/day) or ৳300 for 168 hours (৳42.86/day). The longer window discounts the daily rate by 35.7%. Test incremental qualified contacts and inventory saturation before committing. No reach guarantee. |
| Audience | Owners only. Approved, publicly visible, available home with evidence. Recheck on payment. Restrict to matching public cards including area, budget, category, timing and features. No access to searcher identities. |
| Selection | Owner workspace expands on demand. GET and POST /v1/me/places/{listing}/boost. A saved choice is reversible. Zero days removes a draft. Reject stale references and offer versions. Preserve older settled rows. |
| Checkout | POST …/boost/pay requires the payer, UUID and CSRF. Only an exact server offer opt-in plus live stage, date and validated provider config allows starts. Default off. First save never bills. No renewal. Reject client prices, wrong hosts, changed quotes and duplicate pending windows. |
| Concurrency | Commerce 0003 separates historical fees from one current campaign per home. Lock by listing for changes and by settlement for receipts. Commit pending before HTTP. Retry a timeout with the same key. Definitive provider failure permits a new order. |
| Distribution | A paid receipt starts the clock once. GET /v1/sponsored-matches returns at most four live candidates, randomised over the filtered projection. Render one labelled link on the first results page. Ordinary results, counts, cursors and alerts are independent. No result on an unavailable feed. |
| Frequency | Two hours apart, at most three selections in rolling 24 hours per listing in this browser, retain at most 100 recent entries. Suppress on unavailable storage. A local selection is not a billable impression. Other browsers and clearing data reset it. |
| End conditions | Paid window ends at the exclusive deadline. Reconciliation cannot extend it. Refund, expiry, disappearance or a different lister suppresses delivery. Hidden time still elapses. A card already open dismisses within one minute or sooner at expiry. |
| Staff | Finance sees Boost receipts and reversals. Safety can take down an ineligible home independently. Disable new orders by clearing BOOST_OFFER. Investigate interruptions and agree a remedy before any launch. No paid ranking, raw campaigns, paid badges, pay-per-click or advertiser bidding. |
| Evidence | test_promotion covers prior terms, retries, stale choices, live switch, cross-owner access, bad redirect, verified receipt, sort parity, filter mismatch, stale and rented homes, expiry and repeat refund. exposure.test covers repeat bounds and rotation. |

**Open** rate approval, refund/early stop rules, per-market inventory capacity and settlement integration. A separate paid release must check pre-payment copy, paused time, pending timeout handling and support escalation. The current pilot is saved choices only.

## 43 · Owner Pro

**Recommended** defer billing. **Provisional** ৳999 per month for operators of several homes. [BariViews](https://bariviews.com/en/for-owners) sets a local reference for accessible landlord tools. [Avail pricing](https://www.avail.co/pricing) illustrates free and paid landlord services. [Slack’s fair billing model](https://slack.com/help/articles/218915077-Slacks-Fair-Billing-Policy/) demonstrates the complexity of activity-based proration. [Stripe subscription states](https://docs.stripe.com/billing/subscriptions/overview) show why a signup is insufficient for access. Prefer a simple monthly offer only after measuring demand.

| Decision area | Acceptance and rationale |
| --- | --- |
| Audience and value | Multi-property owners or mess operators. Keep messaging, ordinary reports, rent guide, self-print board and review free. Compare demand for portfolio reports, limited credits and a printed QR board. No promises about delivery, top position or verification. |
| Economics | At proposed rates three weekly Boosts cost ৳900. Bundling those would leave ৳99 versus their list value before printing, support and payment costs. Limit allowances, price printing separately or reject the bundle if margins are weak. |
| Activation | Pro card loads account state from GET /v1/me/pro-interest. POST the desired boolean with a new action key. One row per account in commerce 0004. No billing, marketing consent, checkout link, auto-upgrade, quota or access control change. An old device flag is not consent. |
| Retention | Remove on withdrawal or account deletion. Show retry on network failure. Count aggregate interest, withdrawals and demand among repeat owners before a paid trial. Do not export contact lists or imply a launch date. |
| Later gates | Separate acceptance, clear pricing, renewal date, cancellation and refund terms, reminder and tax invoice. Require a confirmed initial charge. Bound credits per period, prevent duplicate renewals and pause new benefits on failed renewal. Downgrade at term end without taking down homes. No trial conversion, proration, transfers or annual contracts until specified. |
| Checks | test_interest verifies isolation, repeat actions, opt-out, erasure and absence of billing. Future subscription states require new tests for recovery, year boundaries, notification failure and cancellation races before launch. |

## 44 · Business sponsorship

**Recommended** a reviewed proposal and explicit quote, with no automatic publication. [Prothom Alo’s advertising page](https://en.prothomalo.com/advertise) illustrates local media sales. [Google Ads review](https://support.google.com/adspolicy/answer/1722120?hl=en) informs creative and destination checks. [FTC native ad guidance](https://www.ftc.gov/business-guidance/resources/native-advertising-guide-businesses) informs visible disclosure as a design reference. A raw self-serve banner or external pixel could mislead renters and expose search activity. With no reliable inventory forecast, avoid a rate card based on guessed reach.

| Stage | Requirements and controls |
| --- | --- |
| Enquiry | Organisation, real contact, email, area, indicative budget, plain text proposal. Choose local offer, area guide or development. Request 7, 14 or 30 days. Legacy inputs default to a seven-day guide request. This is neither an order nor a reservation. |
| Proposed inventory | A labelled local service after an area guide, one guide sponsor credit, or a separate project feature. Exclude messages, maps, urgent safety pages, search rankings and verification evidence. No paid access to renters. |
| Review | Validate business, rights to assets, landing domain, claims, geographic fit and availability. Decline discriminatory offers, requests for advance payments, unverifiable projects, tracking redirects, misleading rent or simulated safety badges. A business cannot self-review under its signed-in account. |
| Price | Quote in BDT for one placement, one area and exact Dhaka dates. Cost floor equals creative review, ops and production plus displaced inventory cost. Confirm taxes, contribution margin and capacity before quoting. A submitted budget cannot select the price. |
| Operations | POST /v1/advertising-proposals is CSRF-protected, throttled and idempotent. The staff question receives structured placement and duration in the trust migration. Staff with question access select quote eligibility, changes or rejection and write a reply. An atomic decision prevents double answers. The audit stores the outcome. Optional inbox forwarding never replaces the queue. |
| Non-delivery | The requester gets a reference. If mail is down, use the contact in the protected queue and record follow-up. Purge answered proposals on the existing 180-day schedule. A revised proposal can cite the original reference. |
| Release gates | Independent approval of final creative, signed quote, cleared funds, no overlapping sold slot, accessible label, explicit start and stop, report link, takedown authority, delivery report and agreed credit/refund for downtime. No third-party ad serving or live campaign was authorised. |
| Acceptance | test_questions covers duplicate mail, invalid contact and no inbox. test_console checks permissions, invalid window, unsupported placement, forced outcome, repeated decisions and audit. The web quality suite covers failed submission with preserved inputs. |

## 45 · Dated checks and renewal

**Existing** independent review, representative consent and vacancy confirmation. **Provisional** a rolling 90-day staff evidence window aligned with the current mandate cycle, subject to operational review. [Bikroy safety advice](https://bikroy.com/safety-tips.html) encourages inspection. [Airbnb location verification](https://www.airbnb.com/help/article/3776) separates location from other credentials. [Google Business Profile evidence](https://support.google.com/business/answer/14271705?hl=en) separates location from management authority. These sources do not prescribe our intervals. A longer window reduces visit cost but weakens recency. Measure recheck backlog, interruptions and stale reports before launch.

| Step | Policy and checks |
| --- | --- |
| Authority | A listing declaration and independent owner permission are required. Inspect ownership or management evidence on site. Phone possession alone is insufficient. A representative also needs a current listing-specific mandate. Withdrawal or expiry wins immediately at query time. No ID scans or private address in the public projection. |
| Visit | Check the home in person, take current on-site photos and record the three checks separately. A reviewer cannot approve their own listing. Reject missing or future evidence. No payment can satisfy a check. |
| Timers | Vacancy expires at 14 days by default. Required evidence expires at the earliest of the three dates plus 90 days. Optional phone evidence cannot extend it. Keep timestamps timezone-aware. Offline copies and previously cached pages are snapshots. Search cache has up to 25 seconds of grace. |
| Renewal | Search, detail and promotions filter at read time. Every five minutes, queue up to 100 eligible, available, recently confirmed homes with missing or expired checks. Lock and skip busy rows, advance version once, retain history. Rented, paused and stale vacancies wait until reopened or reconfirmed. Staff re-record expired checks before approving. |
| Operations | Discovery 0009 backfills the projection from historical checks in one update. Run rebuild_search after deployment. Keep the beat worker active. Compare expiring stock to visit capacity. Alert staff on overdue queue age and investigate disputes via the existing report and send-back workflow. |
| Communication | Name and date each check. Explain the vacancy and staff clocks separately in terms, assistant, owner workspace and reviewer checklist. Show a sample only in preview. Review means evidence of that visit, never a guarantee, ownership title opinion or rent protection. |
| Acceptance | test_recheck covers exact cutoff, independent clocks, worker absence, duplicate sweep, future timestamps, phone substitution and reapproval. Existing authority, checkout, projection and inventory regressions exercise connected paths. |

## 46 · Brand and claims

**Preserved** the existing light and inverse artwork, roof-and-F tile and hierarchy. **Recommended for review** “Dhaka rentals. One place.” and “ঢাকার টু-লেট, এক জায়গায়।” The earlier “Every” implied complete coverage. Final public campaign sign-off stays with the founder. [BRAC brand book](https://explore.brac.net/brandhub/wp-content/uploads/2023/06/BRAC-Brandbook.pdf) is a local example of keeping the mark consistent. [GOV.UK link guidance](https://design-system.service.gov.uk/styles/links/) and [WCAG text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum) inform visible actions. The [comparison-card gallery](https://dribbble.com/search/comparison-card-ui) provided visual exploration only. Keep the established plan pair, one optional upgrade section and a separate business enquiry. A large subscription table or a modal upsell would interrupt free posting.

| Context | Specification and acceptance |
| --- | --- |
| Identity | One horizontal 473 × 125 vector. Preserve the roof, building F, window, word spacing and inverse shape. Home hit area at least 44 px and optical alignment from wordmark.module.css. The existing 1.618034 spacing ratio applies to the link area. No claim about psychological effects. |
| Colour | Light mark ink #101926, Space #2065C4, window #2178DC. Dark mark #F7FAFF and #86BBF4. UI tokens mirror the source SVG. UI navy #1A3358, accent #6B1428, canvas #F6F7F9, surface #FFFFFF, text #0F1F34. Keep status text alongside colour. |
| Delivery | Square roof-and-F icon for tabs and app tiles, current maskable asset, unaltered intro timing, reduced motion, high contrast fallback, light/dark usage, meaningful alternative text. Retain current fonts, responsive wrapping, buttons and focus indicators. |
| Claims | First screen, metadata and footer have one local promise. Show known costs and uncertainty. Separate confirmation from inspection. A representative needs authority. No guarantee of vacancy, exhaustive coverage, safety, reach or tenant conversion. Label speculative prices and sponsored placements. |
| QA | brand.test compares token values with actual vectors, artboards, spacing and bilingual hero/footer parity. Review mobile, tablet and desktop for clipping and focus. A copy change requires both languages plus assistant, terms and applicable metadata. No new artwork, customer story or model endorsement. |

## 47 · Repository and authorship

**Observed** via repository and branch metadata on 31 December 2026. Tanzamul-Azad/FindSpace is public, standalone, with protected main. The local RentHome remote resolves to this repository. **Preserve** current ownership, visibility, permissions and protection. Public code enables review and visible work, but also copying and exposure of anything committed. Private access limits readership and can change how activity is shown. Obtain owner approval for transfers, visibility, collaborator access, licence changes and release secrets. [GitHub visibility guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility).

| Check | Operating rule |
| --- | --- |
| Identity | For this authorised joint work Tanzamul-Azad is the primary author and committer. Azfar99 is the human co-author. Use a linked address and the Git trailer separated from the body by a blank line. No AI identity, blanket attribution to others, fake contributions or backdating. [Multiple authors](https://docs.github.com/en/pull-requests/how-tos/commit-changes/creating-a-commit-with-multiple-authors). |
| Milestones | Review scope and status first. Keep unrelated work untouched. Commit functional units, associated tests and evidence. Verify the diff, both identity fields and trailers before upload. Never publish credentials, real contacts, database files, reports with production data or browser profiles. |
| Integration | Short branch, ordinary push, pull request against main, wait for required CI, recheck head and base, merge commit preserving individual commits. Stop on divergence or required approval. Never bypass protection or force-push. Verify remote main and CI. Deployment stays manual. [Merge methods](https://docs.github.com/en/pull-requests/reference/pull-request-merges). |
| Attribution | GitHub determines credit from account associations and repository and branch eligibility. Contributions can take up to 24 hours. A day has one intensity square, not one square per commit. Verify co-authors in the commit UI and review each profile separately. No guaranteed total. [Profile reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference) and [missing contributions](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/troubleshooting-missing-contributions). |
| Recovery | Preserve review history. If a regression appears, make a reviewed corrective change. Do not rewrite shared history. Reverse schema changes only after protecting new receipts, campaign choices and screening decisions. |

## 48 · Assistant routing

**Decision** keep the live service on FindSpace rules and local search. No external credentials, free-tier traffic, metered spend or provider benchmarks were used. **Optional experiment** on synthetic preview questions only. Bangladesh’s [EBLICT project](https://bangla.gov.bd/bn/contact) is local language context, not a model quality benchmark. Test Bangla, English and mixed-script requests against the same expected filters before choosing a provider.

| Option | Evidence, economics and trade-off |
| --- | --- |
| Local | No third-party token fees. Existing compute and maintenance still cost money. Exact filters, dated facts and direct choices remain available during an outage. More paraphrases require rules and local tests. |
| Gemini | The standard paid Gemini 3.5 Flash-Lite schedule lists USD 0.30 input and 2.50 output per million tokens. [Pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite). Review differences between free and paid use, including improvement and human review provisions. [Google terms](https://ai.google.dev/gemini-api/terms). Never treat a free quota as a privacy approval. |
| OpenAI | GPT-6 Luna short-context standard pricing lists USD 0.10 input and 0.50 output per million tokens. [API pricing](https://developers.openai.com/api/docs/pricing) and [model](https://developers.openai.com/api/docs/models/gpt-6-luna). Disable stored responses. Separate abuse-monitoring logs may still be retained, typically up to 30 days under standard controls. [Data controls](https://developers.openai.com/api/docs/guides/your-data). |
| Scenario | At 1,000 calls with 3,000 input and 300 output tokens each, uncached text only, the arithmetic gives USD 1.65 for Gemini and 0.45 for OpenAI. Multiply by actual calls per question, including follow-ups, tool context and fallback. Excludes long contexts, exchange rates, taxes, storage, retries and future rate changes. Recheck terms before purchase. |

| Control | Verification |
| --- | --- |
| Defaults | ASSISTANT_PROVIDER defaults to rules. Unknown value, missing selected key, disabled budget or non-preview stage disables external routing. A key alone cannot activate it. Keep secrets out of browser bundles, logs, examples and source control. |
| Consent | GET /v1/assistant returns the available route only in an eligible preview. The panel starts unchecked. POST must match that route. No consent on stale provider metadata, pasted deep links or a failed capability read. Route options are gemini, openai and a deliberately disclosed gemini+openai failover. Prefer a single provider. |
| Data | Send the latest redacted question, validated public context and scoped tool output only. Previous conversation stays local to FindSpace. Reject sensitive patterns before routing. Names or informal addresses may evade detection. Test with synthetic data. No profile, private messages, exact address field, OTP, document or contact endpoint is a model tool. |
| Limits | Shared default 900 external calls per Dhaka day, six attempts per question, four tool rounds per provider, 12-second overall deadline, 7-second individual timeout, bounded response body. Unknown quota or invalid output falls back to local search. Deployment must use a shared atomic cache for a multi-process quota. A call cap is not a currency cap. |
| Safety | No redirects, off-site instructions, booking, billing, account actions or phantom prices. Structured facts outrank generated text. Keep local ambiguity, correction and filter checks. Disable by returning to rules. Test blocked private questions, redaction, tool limits, wrong budget, provider refusal, repeated errors, missing cache, history exclusion and live-mode isolation. |
| Release | Compare exact-filter match, unsupported claims, refusal rates, p95 latency, Bangla comprehension and total cost versus rules. Require privacy review, contract, current rates, currency ceiling and rollback rehearsal before any external launch. Do not retain user prompts for analytics. |

## Delivery and verification · 31 December 2026

The [base revision](https://github.com/Tanzamul-Azad/FindSpace/commit/c78cc42) predates these changes. Run `git show --stat <revision>` for the files and tests at each milestone. The controls above separate the implemented preview from outstanding commercial approvals.

| Task | Main changes and revisions | Local acceptance evidence |
| --- | --- | --- |
| 41 | inventory review, checkout, price contract, assistant facts, i18n, ADR 0023 · ccd9292 f3442df c10b106 | test_checkout and pricing.test passed, including legacy debt and both languages. No new fee table. |
| 42 | commerce/promotion.py, discovery/services.py, search/sponsored.tsx, workspace/boost.tsx · 8b043dc e3ba909 d4ba1dc 20cea72 21b437f | test_promotion, test_promotion_report and exposure.test passed. Saved, reloaded and withdrew a choice. Replayed a provider response with synthetic data. |
| 43 | commerce/services.py and workspace/pro-card.tsx · ac2d95c acf315b | test_interest and product-policy.spec passed. Reload and withdraw succeeded. No subscription or debit. |
| 44 | trust/console_views.py, advertising-form.tsx, question-case.tsx and schema · 6a10ad3 58ab326 957419d | test_console and the browser proposal flow passed. Scope, duration, single review and request reference checked. |
| 45 | verification/services.py, inventory/tasks.py, discovery/fresh.py and workspace · b820559 2aa7442 126da72 | test_recheck and workspaces.spec passed. Confirmed sample handling separately from live evidence. |
| 46 | packages/ui/src/styles.css, landing and site translations · 52926da b1c631a | brand.test and language parity passed. Checked both sets of vectors, mobile pricing and tablet layout. No schema change. |
| 47 | AGENTS.md, CLAUDE.md, repository review · b73a710 | Checked author and co-author fields, branch protection and base. Verify integration in the protected branch history. No access changes. |
| 48 | ai/services.py, model.py, wire.py, assistant contract, panel and settings · 90e0396 60afbe2 87d6b81 | test_model passed with controlled substitutes including quota and cache failure. No live model benchmark. |

Additional coverage and operator guidance in 929ad73, 63b636e and 197c057. The local run used isolated PostgreSQL, synthetic accounts and the production web build. Lint, types, API checks, migration drift and OpenAPI validation passed. 447 API, 136 web and 15 translation tests passed. Across Chrome runs 214 applicable cases passed, with 20 existing layout-specific exclusions. The first run exposed a preview eligibility mismatch and a story selector matching two elements. After correcting them, all 37 applicable cases in the three affected suites passed, including the five earlier failures. No tests were disabled. The bilingual review covered pricing, advertising, Boost, Pro, terms and results at 390, 768, 1024 and 1440 px. Browser emulation cannot verify physical devices.

Before an environment upgrade, back up the target database, pause old checkout starts, apply commerce 0003 and 0004, trust 0004 and discovery 0009, refresh search, then verify worker schedules and sample isolation. Use `python manage.py promotion_report --month YYYY-MM` for aggregate demand and original-month receipts. See the [report definitions](../apps/api/modules/commerce/README.md) and [release runbook](runbooks/release.md). No live migration, deployment, customer traffic, charging, subscription or ad publication is part of this change.
