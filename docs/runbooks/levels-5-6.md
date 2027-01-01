# Level 5 and 6 · pre-launch decision gates

Use this with [release and recovery](release.md). Baseline 39a0530. These are local checks. They do not authorize a DNS change, purchase, message, payment, production data collection, migration or publication. Preserve the current preview default and free ordinary posts. Never put credentials, contact lists or storage keys in this repository.

## 49 and 52 · service and edge

Run `bash infra/deploy/test-release-config.sh` and `node --test infra/deploy/monitor.test.mjs` from the root. The former isolates credential generation and replaces Docker and OpenSSL calls with local fixtures. In the deployment environment use one literal SITE_STAGE, SITE_DOMAIN and ADMIN_PATH. Shell overrides are replaced with validated file values. Keep the trailing slash on the staff path. Live requires a literal RECOVERY_ROOT such as /mnt/findspace-recovery on the independent mount. Do not use live on localhost. Preserve the previous image digests, application configuration and TTL for controlled rollback.

After approval, compare the provider's origin address with authoritative DNS and independent resolvers, including IPv6 if advertised. Verify TLS hostname, chain, renewal and HTTP redirect. Test Django's public host and CSRF origin through the real proxy chain. Verify that untrusted clients cannot supply their own client identity. Count and document trusted hops again if adding Cloudflare. The current two-hop setting assumes Caddy and Next. Test direct-origin restrictions before trusting additional headers. [Full strict](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/full-strict/) requires an appropriate origin certificate. Monitor before enabling [bot mitigations](https://developers.cloudflare.com/bots/get-started/bot-fight-mode/). Recheck Google callback, push, sign-in, indexing and probes for unexpected challenges.

MONITOR_DOMAIN is a hostname. The workflow checks the public edge, dependencies, valid count (including zero), both locales and the install manifest. Redirects and successful HTTP responses with unexpected content fail. It emits paths, duration and reason without printing bodies. Its cron is approximate. Confirm an on-call recipient, a missed-run alarm outside this host, alerts for error spikes, certificate horizon and disk, and one real failure and recovery with acknowledgements. Compare our status check with [Cloudflare health checks](https://developers.cloudflare.com/health-checks/) before deciding who monitors the monitor.

## 50, 51 and 55 · external integrations

- Keep the sales flag, merchant credentials and SMS sending off. Use a separate approved provider test tenant for acceptance. Deploy compatible workers before publishers. Drain legacy invitation jobs under the old contract before cutover. Unbound retries are deliberately suppressed. Never requeue an outdated code or invitation to bypass a refusal.
- Configure verified sender, TLS and [mail authentication](https://support.google.com/a/answer/81126?hl=en). Test OTP, sponsorship inquiry, alert, unsubscribe, bounce and throttling in controlled inboxes. Record UTC, template, provider status and masked test alias. Never retain OTP values. Register exactly `https://<host>/api/v1/auth/social/google/callback` in [OAuth](https://developers.google.com/identity/protocols/oauth2/web-server). Test grant, cancellation, stale replay, returning account and switched browser. Direct token exchange is server-to-server.
- SMS_BACKEND=https needs SMS_URL, SMS_TOKEN and explicit SMS_SEND_ENABLED. Confirm sender ID, Unicode segmentation, template authorization, expiry, opt-out, duplicate delivery and receipts with approved numbers. Check vacancy reminders and revoked grants separately. Provider acceptance cannot establish handset delivery.
- Recheck merchant status against a current regulator source and obtain the merchant agreement. A [historical Bangladesh Bank report](https://www.bb.org.bd/pub/annual/psdreport/paymentreport_dec2025.pdf#page=78) is insufficient for onboarding. Confirm hosted URL, token, independent status lookup, order, amount, BDT, merchant, idempotency and refund mapping against the chosen provider. Adapt to the signed contract before enabling it. Verify decline, timeout, cancellation, duplicate status, late settlement, full reversal and receipt reconciliation against a separate statement. Escalate mismatches. Never change receipts manually. Pause new sales by clearing BOOST_OFFER while maintaining reconciliation for outstanding orders. Standard listing and renter access remain free.

## 53 and 54 · recovery and privacy

After migrations in a disposable database, run from apps/api. These reports print counts and intentionally fail when gates are unmet.

```sh
python manage.py check --deploy --fail-level WARNING
python manage.py migrate --check
python manage.py audit_retention --strict
python manage.py checkout_health --strict
python manage.py audit_listings --pilot-minimum 15
```

Use the deployment settings for the first command. The existing HSTS preload exception stays a separate domain-owner decision. A live ready response requires the recovery marker, less than 900 seconds old and never future-dated. A heartbeat alone does not verify recovery. Test [logical restore](https://www.postgresql.org/docs/16/app-pgrestore.html) separately from [point-in-time recovery](https://www.postgresql.org/docs/16/continuous-archiving.html). Agree recovery time and acceptable data loss, location, key custody, retention and recovery operators first. On a clean host deny outbound delivery, verify the base and media checksums and required WAL, restore to the named point, compare database and actual media, boot a compatible image, then verify search, login and paid ledger. Rehearse failback while writes are frozen. Do not bind a production volume to the drill. Reconcile post-snapshot deletions before exposing restored data. Record actual start, recovery point, validation time, missing files and operator sign-off.

Review the following register with Bangladeshi counsel against the [Personal Data Protection Act, 2026](https://bdlaws.minlaw.gov.bd/act-details-1692.html?lang=en), applicable rules and actual processor agreements. This is an engineering inventory for review. It is not a legal determination.

| Data and purpose | Operational cutoff to check | Decision still needed |
| --- | --- | --- |
| Sessions, CSRF and offline state | Session expiry, sign-out and account change | Inventory device storage and any non-essential tools before enabling analytics |
| OTP, replay keys, pending delivery | 24 h cleanup, separate short OTP validity | Broker and provider logs, rate limits, abuse holds |
| Notifications, sign-in events and delivery receipts | Notices 30 d, security events and delivery 180 d | Document access, processor deletion and justified exceptions |
| Questions | 180 d after answer | Unanswered questions need a separately approved limit |
| Matching | Earlier of 14 d and end of move-by day in Dhaka | No public release pending lawful basis, consent, minors and re-identification review |
| Visits, photos, identity, commercial ledger and backups | Outside automatic counts where not explicitly listed | Agree deletion, dispute retention, key custodians, redaction and export procedures |

The retention report counts due records and records more than one daily sweep behind. Investigate scheduler, job errors and processor receipts before remediation. Never delete in response to this report alone. Record who handles access, correction, withdrawal, breach escalation and third-party transfer requests. Match published Bengali and English notices to actual policy versions and test sign-out on a shared phone.

## 56 · field and pilot evidence

Use a private evidence system for consent and authorised photographs. In the operational register keep a pseudonymous listing reference, locality, visit date, checker role, permission expiry, image provenance, monthly components, advance, move-in date, last confirmation and withdrawal state. Never put a phone number, exact location or document in test output. The local gate counts current, non-sample public projections with a photo, known monthly and advance terms, vacant today and more than a day of validity. It does not prove field work. Select 15–30 approved homes for review. Reconfirm stock before inviting participants. Test low and mid-range Android hardware on Wi-Fi and weak mobile data, including offline return and Bangla entry. Verify preview exclusion and check only approved public URLs after launch using [Search indexing guidance](https://developers.google.com/search/docs/crawling-indexing/block-indexing). Stop the pilot on privacy leakage, unapproved fees, failing auth, stale stock or inability to restore.

## 57, 58 and 60 · measured expansion

See [market analysis](../../apps/api/modules/discovery/README.md), [route samples](../../apps/api/modules/geo/README.md) and [private matching](../../apps/api/modules/reputation/README.md). On an isolated synthetic instance enable HOUSING_NEEDS_PREVIEW=true in both processes and the browser test environment. Use development settings for Django. Visit /bn/me or /en/me signed in. Disable the flag on both processes afterwards. API access also requires DEBUG and preview. The request's move-by date and two independent opt-ins are separate from permanent account preferences. Only a listing owner can query demand for that home. The first 50 visit slots cover 30 days. Eligibility after self-reported attendance never publishes a rating.

Before model work obtain approved non-sample observations. Use time splits, separate owners across train and evaluation where feasible, audit sparse segments and leakage, compare ranking with freshness, rent error with the area median and review precision with human decisions. Report uncertainty. Only opt-in evaluation should collect outcomes. Never auto-sanction or infer sensitive traits. Approve rollback and per-city supply, field coverage, landmark and travel validation before exposing a new city. Benchmark concurrent realistic distributions and p95/p99, cache consistency, query plans and resource use on staging before considering a separate search service.

## 59 · install and store decision

Preserve the [PWA](https://web.dev/learn/pwa/web-app-manifest) identity at /en. Exercise both search shortcuts, installation, offline return and icon masks. For Android first evaluate a [Trusted Web Activity](https://developer.chrome.com/docs/android/trusted-web-activity/overview/). Require an approved host, package and Play signing SHA-256 certificate. Limit Android intent filters to public listing links and verify on installed devices with the [web association procedure](https://developer.android.com/training/app-links/configure-assetlinks). Do not use the upload key as a substitute. Apple needs the actual application identifier and [associated domains entitlement](https://developer.apple.com/documentation/xcode/supporting-associated-domains). Check the [App Review Guidelines §4.2](https://developer.apple.com/app-store/review/guidelines/) before funding a wrapper. Assess device-specific value such as reliable offline visits. The two .well-known routes intentionally return uncached 404 responses in preview or without release configuration. Association metadata alone cannot install, sign, submit or approve an app.
