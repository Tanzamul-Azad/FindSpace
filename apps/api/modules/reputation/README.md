# Module: reputation

**Owns:** stories: how it went for a person, in their own words. Later (Phase 2): reviews of places and mutual confirmations.

- A signed-in person writes one story from their account page (`/v1/me/story`). It waits until staff read it in the console (`/v1/staff/stories`); changing the words sends it back.
- `/v1/stories` gives the public ones: first name, renter or owner, area. Never a full name, photo or contact.
- Stories from `seed_sample` carry `sample: true` and the page says so. They disappear as soon as one real story is shown.
- No stars or averages, and nobody can write a story for someone else. Never show a rating before real reviews exist.
- A story goes when the person takes it back or deletes the account.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.

## Housing requests and visit preview

Only local development with synthetic records, DEBUG enabled, SITE_STAGE=preview and
HOUSING_NEEDS_PREVIEW=true. The switch defaults off. Keep it off in shared environments.
Every route below needs an authenticated session. Writes require CSRF and Idempotency-Key.
See @findspace/contracts/housing-needs.

- GET /v1/me/housing-need returns only the caller's request. PUT replaces it atomically.
  Use expectedVersion 0 to create, or the last version read to edit. POST
  /v1/me/housing-need/withdraw with that version to remove. Re-read after a 204 or 409.
- Choose a supported area, category, whole monthly BDT ceiling and move-by date within
  90 days. Explicitly allow at least one audience. Requests stop matching after 14 days or
  at midnight in Dhaka after the move-by date, whichever comes first. The hourly sweep
  erases expired requests. Account deletion erases them immediately even with preview off.
- Eligibility is applied to all matches before the limit. At most six currently visible
  homes open to all, available in time with known monthly bills in budget, excluding one's own.
- Roommate interest requires mutual consent to sharing, the same area and category,
  move-by dates within seven days, and ceilings no more than 20% apart. Whole flats excluded.
- GET /v1/me/housing-demand/{listing} is limited to the caller's own visible home.
  Only matching opt-ins count. Both interest indicators suppress fewer than three others
  and show 3+ or 10+ only. These are signals of interest, never contact permission.
- GET /v1/me/housing-portfolio summarizes the caller's inventory, first 50 upcoming
  visit slots over 30 days and recent attended homes. Group tours share a slot.
  Simultaneous visits to different homes are flagged, without changing bookings.
  The eligibility list considers the renter's last 20 distinct attended homes in 30 days,
  excludes closed homes and blocked conversations and publishes no reviews.

Before any shared pilot, review re-identification risk across repeated queries and shifts in
the bands, business rules, retention and consent copy. Attendance is self-reported.
Public ratings, contact exchange and review publication remain disabled.
