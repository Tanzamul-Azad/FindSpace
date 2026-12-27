# From a search to a visit

The reference points are the [team’s rental benchmarks](../INSPIRATION_NOTES.md), [Airbnb’s price presentation](https://news.airbnb.com/total-price-display-is-now-standard-globally/) and [GitHub’s inbox filters](https://docs.github.com/en/subscriptions-and-notifications/how-tos/viewing-and-triaging-notifications/managing-notifications-from-your-inbox). Keep the FindSpace typography, navy surfaces, mint availability state, existing navigation and bilingual controls.

| Decision the reader needs to make | Design and fallback |
| --- | --- |
| Did the search understand me? | Reuse the search filters and preserve unrelated choices in follow-ups. Ask which place the user means when several fit. Keep uncertain charges visible. |
| Is this still available? | Print a tappable QR with a quiet zone. Resolve public availability on every visit. A rented home leads to comparable homes. Paused and private homes stay undisclosed. |
| Can I send this to someone? | Share a canonical public link. Give crawlers a 1200 × 630 image with the monthly estimate, location, confirmation date and QR. Native text follows the selected language. Offer a download after the preview renders. Its QR landing text refers to a shared card. The PNG uses English to avoid missing Bangla glyphs in the server renderer. |
| What would I pay? | Present the monthly estimate separately from the first month plus advance. A missing bill makes the estimate a lower bound. A missing advance makes the amount due unknown. Print, copy or select manually. Private estimates for missing bills and a monthly budget stay in page state and never enter the original receipt. |
| Can I read this without a connection? | Offer a local copy explicitly and explain shared-device visibility before saving. Keep only a public reference, title, price and save date. Preserve the URL on failure and allow a retry or removal. Refresh a changed snapshot only on request. |
| Should I leave for a visit? | Keep the agreed time visible above the conversation. Within 24 hours, the renter can ask for a vacancy check. The lister can confirm or cancel. Offer a local 30-minute calendar event with a reminder one hour before the visit if that time is still in the future. The downloaded file is a snapshot. Afterward, the renter can report attending for seven days. |
| How did my listing perform? | Lead with reach, conversations, agreements and reported visitors. Show phone reveals, reply rate and median first reply below. Explain the counts on demand. Separate loading, unavailable, no listings and no activity. |
| What needs attention? | Offer a type filter, unread-only control and links to the source. The latest update replaces earlier activity on the same subject. Reading a notification leaves the conversation itself intact. Five per-account controls apply to future in-app entries independently of email and SMS. |

## Layout checks

At 390 px the listing actions stay accessible above the fixed navigation. Keep owner metrics in two columns and the receipt in one. At 768 px the metrics expand to four columns. At 1024 px the short Insights label fits under its icon in the collapsed rail. At 1440 px the rail and listing panel can sit alongside the content. Check both languages, keyboard actions, reduced motion and read/unread states.
