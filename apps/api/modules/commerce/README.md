# Module: commerce

**Owns** the immutable BDT ledger, historical listing receipts, optional Boost orders and revocable Owner Pro interest. Sponsorship inquiries go to trust. Standard publication is always free under [ADR 0023](../../../../docs/adr/0023-free-listings.md).

The owner saves a plan separately from checkout. For each duration the owner overview lists the vacancy and staff renewals that would fall inside the window. Before starting an order, recheck public visibility and both deadlines under the inventory lock. A saved plan may need renewal before it can be paid. Only a verified provider settlement can start a paid window. Keep `BOOST_OFFER` and `CHECKOUT_START` empty during preview. Reconcile existing orders even when new starts are off. A confirmed full refund creates one offset. Never edit or delete a receipt or reverse a provider debit by hand.

Staff use `/v1/staff/money` for the book and monthly export. Run `python manage.py promotion_report --month 2026-12` on the trusted API host for non-identifying JSON. If omitted, the month defaults to the current Dhaka month. The two sections have different clocks.

- `bookedBDT` groups Boost receipts by the original ledger month. A later full reversal reduces that month’s net. Use the ledger for cash movement dates, processing costs and other income.
- `current` shows saved choices, pending orders, unexpired paid windows, Pro interest and unanswered campaign inquiries as of the report. A paid window can be ineligible for display. This snapshot cannot measure impressions, conversions or historical demand.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
