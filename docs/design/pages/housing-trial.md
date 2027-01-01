# Account · local housing trial

**Job.** Let a renter describe one time-limited need, pick who may count it and withdraw in the same place. A lister checks their own visit clashes without receiving names or contact details.

- Retain the existing signed-in account hierarchy and Section component. No new frame was supplied. The trial sits between the profile sections and alerts.
- The primary action is the request button. Withdrawal stays beside it. No promotional banner, fabricated demand or public profiles.
- Use the sky and mist surfaces, navy actions, field tokens and a single-column form switching to two columns where space allows.
- Use native labels, date and number controls, visible feedback, separate consent and bilingual account text. Keep whole flats out of roommate matching.
- Show loading, failed fetch with retry, no matches, suppressed group counts, expiry, conflict refresh and success. Offline writes must be retried with the same key.

Reference patterns considered were [Airbnb wishlists](https://www.airbnb.com/help/article/1236) for personal scope, [Zillow email controls](https://zillow.zendesk.com/hc/en-us/articles/16115195331091-Email-types-consumers-can-receive) for explicit purposes, [rooms and beds](https://mobbin.com/explore/screens/d9a4e825-7187-443c-b5b2-c7bedb3f3eb4) for grouped controls and [property filters](https://dribbble.com/shots/27597126-Property-Search-Filter) for constraints before actions. The existing FindSpace account layout governs.

Verified both languages at 390, 768, 1024 and 1440 CSS pixels. No page or form overflow, 48px buttons. Chrome phone and desktop exercised the Bangla update with axe, language switch, invalid consent, flat selection, editing and withdrawal. A small viewport requires scrolling to see all results. Real hardware, assistive technology, Lighthouse and design-tool audits are outstanding. No production visibility by default.
