# Module: commerce

**Owns** the immutable BDT ledger, historical listing receipts, optional Boost orders and revocable Owner Pro interest. Sponsorship inquiries go to trust. Standard publication is always free under [ADR 0023](../../../../docs/adr/0023-free-listings.md).

The owner saves a plan separately from checkout. For each duration the owner overview lists the vacancy and staff renewals that would fall inside the window. Before starting an order, recheck public visibility and both deadlines under the inventory lock. A saved plan may need renewal before it can be paid. Only a verified provider settlement can start a paid window. Keep `BOOST_OFFER` and `CHECKOUT_START` empty during preview. Reconcile existing orders even when new starts are off. A confirmed full refund creates one offset. Never edit or delete a receipt or reverse a provider debit by hand.

Run `python manage.py checkout_health --strict` before and after changing checkout settings. It emits only aggregate counts and makes no gateway calls. A nonzero exit means the local ledger needs review or polling is off while pending or paid orders remain. The oldest attempt age includes failed attempts. It cannot prove a successful payment or a healthy worker. Inspect worker errors alongside the counts. The scheduled sweep polls at most 20 paid and 20 pending orders every five minutes. Disable new sales by clearing `BOOST_OFFER` while leaving settlement checks enabled.

Before activation, the merchant must approve the offer and validate the adapter contract against the selected gateway sandbox. Verify start retries using the order UUID, authenticated status, terminal failure, duplicate settlement, amount and currency mismatch, and one full refund. Compare the immutable BDT ledger with the provider statement. Browser returns never establish payment. A real provider may need its own adapter behind this contract. Standard listings always remain free.

Staff use `/v1/staff/money` for the book and monthly export. Run `python manage.py promotion_report --month 2026-12` on the trusted API host for non-identifying JSON. If omitted, the month defaults to the current Dhaka month. Read these measures separately.

- `bookedBDT` groups Boost receipts by the original ledger month. A later full reversal reduces that month’s net. Use the ledger for cash movement dates, processing costs and other income.
- `current` shows saved choices, pending orders, unexpired paid windows, Pro interest (including a separate count of accounts with at least two approved owner listings, excluding samples) and unanswered campaign inquiries as of the report. A paid window can be ineligible for display. This snapshot cannot measure impressions, conversions or historical demand.

- `proChanges` counts joins and voluntary withdrawals by Dhaka month after migration 0005. Null means there are no recorded changes for the month. These are changes, not unique people. No history was reconstructed. Erasing an account removes current interest without counting a marketing decision. Never infer revenue or consent to contact from these totals.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
