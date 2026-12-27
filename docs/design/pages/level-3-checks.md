# Level 3 acceptance review

These 120 items describe the behavior to preserve across ten rental tasks. They combine automated assertions, implementation review and responsive layout checks. The test totals are reported separately in [project status](../../STATUS.md). See [design decisions](renter-journey.md) for trade-offs.

API references start under `apps/api/modules`. Web features are in `apps/web/src/features`, browser scenarios in `apps/web/e2e`. Query limits refer to the named service fixtures. They do not measure end-to-end latency.

## 31. Understand a compound search

Let someone describe a home, price and moving date in one sentence.

1. Read Bengali digits together with Bengali words.
2. Recognize Banglish variants such as `sare choy hajar`.
3. Combine English tens and units, including hyphenated numbers.
4. Interpret half-thousands and thousands plus hundreds.
5. Support decimal lakh amounts and k suffixes.
6. Use the upper end of a rent range, including an en dash.
7. Keep advance and deposit figures separate from monthly rent.
8. Keep phone numbers out of numeric filters.
9. Read day-first dates and ISO dates including leap years.
10. Ignore impossible calendar dates without losing valid filters.
11. Resolve relative dates across a year boundary.
12. Combine multiple home types, area suffixes and Wi-Fi in one result.

**Evidence** · API discovery/tests/test_phrases.py, test_renter.py and the search parser.

## 32. Keep assistant answers grounded

Let someone refine a request without repeating it or losing a constraint.

1. Remove only the amenity named in the correction.
2. Carry the category and price ceiling into follow-ups.
3. Resolve ‘this room’ on a specific listing.
4. Ask which listing when more than one fits.
5. Treat a floor number separately from a result position.
6. Clarify a choice of two landmarks before searching.
7. Offer relevant filter changes for narrow searches.
8. Distinguish minimum totals from complete move-in estimates.
9. Reject a provider changing an explicitly supplied budget.
10. Reject unsupported guarantees and external redirects.
11. Fall back to deterministic rules on invalid model output.
12. Reuse the parsed request and area catalogue within one assistant turn.

**Evidence** · API ai/tests/test_followups.py and test_model.py, web assistant/say.test.ts and assistant browser flows.

## 33. Share a public listing

Help a recipient evaluate the home and check its current status without inheriting the sender’s state.

1. Strip private query parameters and board tracking from the shared URL.
2. Localize the social title and description for the selected language.
3. Version the social image URL in link metadata.
4. Resolve the selected public listing again for the image request.
5. Return 404 without caching when the public card is unavailable.
6. Render a 1200 × 630 PNG with the FindSpace mark and a QR code.
7. Display the area, monthly estimate and vacancy check date.
8. Distinguish sample listings and partial estimates.
9. Preview the image without making copy depend on image availability.
10. Allow a PNG download only after the preview loads.
11. Offer native sharing when supported and handle cancellation.
12. Preserve manual selection when clipboard access fails and keep the dialog scrollable.

**Evidence** · Web listing/share-actions.tsx, listing/share-image.tsx, app/share route, metadata and journey.spec.ts.

## 34. Recover from lost connectivity

Keep only the public summaries a visitor chooses and make returning online clear.

1. Install the production worker on supported origins.
2. Cache only the anonymous fallback and the wordmark.
3. Remove old FindSpace cache versions without clearing unrelated caches.
4. Use a network-first navigation fallback and leave API requests alone.
5. Keep the requested address and let the user retry it.
6. Use Bengali or English for offline navigation and the saved shelf.
7. Explain shared-device visibility before opt-in.
8. Keep only listing ID, title, price and save timestamp.
9. Reject unsafe IDs, invalid timestamps and duplicate entries.
10. Limit the shelf to 12 and expire entries after seven days on access.
11. Offer an explicit update when the saved display price or title changes.
12. Remove copies individually or at sign-out and sync open views.

**Evidence** · Web public/sw.js, public/offline.html, lib/offline.test.ts and journey.spec.ts.

## 35. Reconfirm and record a visit

Let the renter check before travelling and keep both participants on the same plan.

1. Keep the active appointment visible beyond the first 50 messages.
2. Limit the short thread read to eight queries in the WhatsApp fixture.
3. Allow a renter to request a check only in the final 24 hours.
4. Require an upcoming agreed appointment on a visible home.
5. Let only the lister confirm a pending request.
6. Preserve cancellation when the place leaves the market.
7. Reject another person’s answer or a repeated transition.
8. Replace a superseded proposal and reconcile older cards with new replies.
9. Notify the other participant and show the current state after reload.
10. Download a private 30-minute calendar event in UTC with a stable identifier.
11. Fold Bengali calendar text by bytes and omit reminders already due.
12. Restrict attendance reporting to the renter for seven days after a booked time.

**Evidence** · API messaging/tests/test_visits.py and test_messages.py, web messages/calendar.test.ts, visit-history.test.ts, visits.spec.ts and journey.spec.ts.

## 36. Explain move-in costs

Show how much is due now and whether estimated monthly spending fits a personal budget.

1. Read the current public listing before rendering a breakdown.
2. Identify the property, last confirmation date in Dhaka and example data.
3. Itemize rent, service charge and utilities in the chosen language.
4. Calculate advance on rent alone.
5. Include the first month exactly once.
6. Mark a total with missing monthly charges as a lower bound.
7. Keep an unknown advance distinct from an explicit zero.
8. Support printing, copying and a manual selection fallback.
9. Allow estimates only for charges the owner left unstated.
10. Parse Bengali and Latin digits with lakh or thousands grouping.
11. Reject invalid amounts and advances above 99 months.
12. Show the budget gap without promising savings on partial totals. Reset local values and exclude them from copy and print.

**Evidence** · Web listing/receipt.test.ts, budget.test.ts, budget-planner.tsx, cost page and journey.spec.ts.

## 37. Find comparable alternatives

Give someone a useful next step when a property is rented, without disclosing private details.

1. Read a fresh public listing or the minimum approved rental hint.
2. Keep paused, unknown and private homes indistinguishable.
3. Return public candidates without the rented home’s details.
4. Exclude the source and stale candidates.
5. Match home type and compatible audience.
6. Approximate proximity from public block centres within five kilometres.
7. Keep the highest allowed monthly total within 125% of the original.
8. Prefer candidates within the original monthly estimate.
9. Prioritize complete prices within each budget band.
10. Rank by proximity, price gap, confirmation recency and a stable ID.
11. Limit results to three and handle a missing centre or empty set.
12. Keep the active-listing fixture with 15 candidates to three queries.

**Evidence** · API discovery/tests/test_alternatives.py, inventory/facts.py, geo/services.py and the listing route.

## 38. Print and follow the live board

Make a physical notice useful after the property status changes.

1. Present both Bengali and English on one sheet.
2. Show home type, audience and block-level area only.
3. Carry incomplete price guidance into the board.
4. Distinguish available now from a future date.
5. Show the print date including the Bengali year.
6. Leave an optional blank line for handwriting a phone number.
7. Keep the monochrome copy option legible.
8. Fit the board within the A4 layout.
9. Keep the vector QR edges crisp with a four-module quiet zone.
10. Use the same public destination for tapping and scanning.
11. Open a current status message on the board link.
12. Offer compatible alternatives when the scanned home has been rented.

**Evidence** · Web board/board.tsx, board.css, lib/qr.ts, board.spec.ts and journey.spec.ts.

## 39. Measure owner activity

Distinguish attention, inquiries, replies and actual reported visits for each owner.

1. Scope the report to the signed-in owner’s homes.
2. Use a rolling range of 30 Dhaka calendar days.
3. Require one second of page visibility before recording a view.
4. Exclude owner views and homes outside public results.
5. Deduplicate within 30 minutes per listing and account or session.
6. Keep the listing identifier out of replay paths and ignore retried requests.
7. Separate inquiries from requests for a phone number.
8. Show answered conversations, reply rate and median first reply.
9. Exclude cancelled bookings from agreed visits.
10. Count renter-reported visitors separately from scheduled visits.
11. Distinguish empty, unavailable and loading states at mobile and desktop sizes.
12. Bound messaging aggregation to four queries for 400 conversations across eight homes.

**Evidence** · API analytics/tests/test_insights.py, messaging/services.py, web workspace and journey.spec.ts.

## 40. Control important updates

Help each person find the source of a change and manage future interruptions.

1. Isolate the signed-in feed and prevent shared HTTP caching.
2. Surface messages and visit changes with links to the source.
3. Include saved matches, listing review decisions and vacancy reminders.
4. Keep notification records to topic and reference metadata.
5. Replace the previous entry for the same topic and subject.
6. Filter by topic and unread state with bounded pagination.
7. Mark read or unread without altering the source conversation.
8. Limit bulk reads to the observed latest ID so later notices survive.
9. Dismiss an update without deleting its underlying source.
10. Persist five independent topic choices for future in-app notices.
11. Keep in-app notices available through delivery retries without duplicating reminders.
12. Hide expired notices after 30 days and clear account data on deletion.

**Evidence** · API notifications/tests/test_center.py, availability/tests/test_reminders.py, web account/activity.tsx and journey.spec.ts.

## Release boundaries

Use the synthetic accounts and local service backends for repeatable tests. The preview uses Chrome phone emulation and responsive viewports. Live SMS, email, model providers, third-party link caches, real handset downloads, calendar imports and paper scans require external verification. No live contact data is needed to reproduce the checks.
