# Release and recovery

The operator owns deployment, monitoring and restore. The review lead owns the weekly audit sample. Keep the site in preview until the launch checks below are recorded.

## Operator checks

Set the GitHub Actions repository variable MONITOR_DOMAIN to the public hostname after deployment. The Public readiness workflow then checks HTTPS, API, readiness, count and both languages approximately every ten minutes. Run it manually and verify failure notifications with the operator. Schedules can be delayed. The readiness endpoint reports only HTTP status. The API sees a read-only heartbeat volume, never the database archives. The worker, backup writer and PostgreSQL clocks must agree. Configure a separate missed-run alert before launch.

On a dedicated recovery machine use an approved copy of the same database image. Mount a trusted snapshot of the encrypted recovery filesystem read-only. Run from the repo root with RECOVERY_ROOT and DB_IMAGE set. Never start an application or worker on that copy.

```sh
docker run --rm --network none --entrypoint bash \
  -v "$RECOVERY_ROOT:/input:ro" -v "$PWD/infra/deploy/rehearse.sh:/rehearse.sh:ro" \
  "$DB_IMAGE" /rehearse.sh
```

The script checks media integrity and the base manifest, replays WAL to the exact named point, queries PostGIS and the projection, and reports age and duration. It requires the matching container postgres UID to read archived WAL. Use a fresh snapshot for the 15-minute threshold. CI uses a sample dump, a separate PostgreSQL cluster and synthetic media. The CI check cannot prove off-host access, retention or customer recovery.

## Database and application preflight

Run `python manage.py check --deploy --fail-level WARNING` with the intended deployment settings before migrating. Check the hostname and trusted origin, the pair of Google sign-in settings if used, and the SMTP transport and sender if enabled. Test actual delivery independently. HSTS preload remains an explicit decision. The Compose migration service runs the deployment checks before writing.

Production defaults are 3 seconds to connect, 5000 ms per statement and 1500 ms per lock. Review the connection URL for an explicit connect timeout. Managed workloads can tune DATABASE_CONNECT_TIMEOUT_S, DATABASE_STATEMENT_TIMEOUT_MS and DATABASE_LOCK_TIMEOUT_MS. Migrations override only the SQL limits for their own process. Development and tests default to ten seconds to connect and no service-level SQL deadline. Never carry the test database settings into production.

1. On an isolated rehearsal, apply common 0004, discovery 0010 and all earlier pending migrations. Budget for building the pending-job index. Rebuild the projection and run `python manage.py migrate --check`.
2. Run `python manage.py audit_listings`. Read sample and non-sample counts separately. Visible includes future move-ins. Vacant today uses Dhaka time. Confirmation due in 24 hours refers only to the confirmation window. Evidence or authority may lapse earlier. Missing monthly inputs and unknown advance can overlap. Only use `--require-real` when real stock is expected. It is a single non-sample presence check, not pilot approval.
3. Deploy the API and compatible workers before exposing the new web controls. Pause delivery during a mixed-version rollout. Older senders do not honor a pause. For rollback, disable delivery first and retain both additive columns until all pauses are respected again. Existing in-flight messages cannot be recalled.
4. Compare count, ready, both languages, withdrawal, one pause and resume, one stale edit, and one comparison with incomplete costs. Watch the oldest pending job and scheduler heartbeat. Never substitute a local eager-job run for a broker test.

### Notification worker compatibility

1. Pause delivery, beat and old producers before switching versions. Inventory pending tasks by name, template and age without printing arguments. Old pre-rendered `new_matches` and `still_vacant` payloads lack a revocable source. Quarantine those pending deliveries for operator reconciliation before resuming. Do not replay them as current alerts or purge unrelated jobs.
2. Install compatible consumers before the API and schedulers enqueue `modules.discovery.tasks.deliver_matches` or `modules.availability.tasks.deliver_reminder`. Confirm both tasks are registered. Keep the application secret consistent across these processes. A changed route key intentionally suppresses outstanding sends.
3. In staging, exercise pause, stop, reassignment, price change, expired consent, and a closed vacancy between scheduling and delivery. Test a gateway failure and retry with the same job ID. A suppressed job is consumed without a delivery receipt. Scheduled counts describe handoffs, not provider acceptance. Digest counts reflect up to 50 newly queued homes rechecked before sending. An email already accepted by a provider cannot be recalled or guaranteed exactly once.
4. Monitor oldest pending age, receipt counts, and worker heartbeat. For rollback stop producers and drainers first. Keep a compatible consumer for source-aware jobs until reconciled. Never let old workers claim them.

## Hosted checkout contract

Keep BOOST_OFFER and CHECKOUT_START empty pending approval. Only a separately approved Boost release may select the exact version in commerce/promotion.py. Clear BOOST_OFFER to stop new starts while continuing to reconcile open payments. ADR 0023 permanently retires ordinary listing charges. A live Dhaka date (YYYY-MM-DD) requires CHECKOUT_URL, CHECKOUT_TOKEN and a fixed CHECKOUT_ORIGIN such as https://pay.example.org. The adapter POSTs JSON with bearer authentication, action start or status, a stable UUID reference, integer amount and BDT currency. Starts send that UUID as the idempotency key. A start must return the same checkout for retries. Both responses echo the amount, reference and currency. Start returns an HTTPS url on the configured origin. Status returns pending, failed, paid or refunded. Only an irrevocable uncharged failure with no settlement is terminal. Investigate conflicting statuses against the provider statement before resubmitting. Settled responses include the same unique settlement string and method (bank, card, bkash or nagad). A refunded status means the entire amount was returned. Browser redirects never prove payment.

For a refund, match the receipt to its fee reference, confirm the amount, initiate the full refund with the licensed provider and verify the subsequent reversal in the book and removal of the sponsored placement. The ordinary listing stays eligible under the usual checks. Reconcile unexpected transactions manually with the provider. Review worker errors and delayed pending payments. Do not issue a second charge or a manual ledger reversal. Test with synthetic data before any live enablement.

## Prepare and deploy

1. Use a clean live database and a separate media volume. Deploying over legacy data can hide homes without owner declarations or complete review evidence. Reconcile them privately and collect new submissions. Never copy sample accounts to live.
2. Configure a verified SMTP sender or Google client and test with a controlled account. Sign in, run `python manage.py make_admin <staff-email>` in the API container and enroll the staff authenticator. Exercise recovery with a second authorized administrator. Keep SMS sending disabled.
3. Set the same SITE_STAGE at image build and runtime. For live, mount an encrypted remote POSIX filesystem at RECOVERY_ROOT on a dedicated mountpoint. Isolate each database cluster. Give the PostgreSQL container user write access to its wal directory. Require encryption in transit and at rest, remote version retention and a separate recovery credential. Only after independently verifying the mount, create an empty .remote-ready file there. The file alone proves nothing about encryption.
4. Use infra/deploy/start.sh. It loads compose.recovery.yaml for live. A live backup must have a verified base, recent WAL, a readable dump and matching media. Use external lifecycle rules to retain a full chain including the base preceding the oldest recovery point. Monitor capacity and prune only after a verified replacement. Full media snapshots every five minutes are suitable only for a small pilot.
5. GitHub Deploy requires DEPLOY_HOST, DEPLOY_USER, DEPLOY_SSH_KEY and a verified known_hosts line in DEPLOY_KNOWN_HOSTS. Dispatch from green main. It records the previous SHA in .git/previous-release, checks out the exact revision and verifies public routes. Verify an authenticated sign-in, search, contact and withdrawal manually on staging. Record SHA, timings and any errors.

## Monitor and respond

From a separate host, check /en, /bn/search, /api/v1/health and a controlled search every minute. Alert the operator on two failures or any missed backup threshold. Use a protected agent to run `python manage.py release_health` in the API service every minute. A missing worker heartbeat for 60 seconds or work older than ten minutes fails readiness. Alert on unhealthy containers, WAL archive failures, free space below 20%, an inaccessible remote mount or a latest marker over 15 minutes old. Check actual delivery to a controlled inbox independently. The marker records snapshot start time. Check archive continuity separately.

On failure record time, current SHA and impact without request bodies, contact details or tokens. Stop the release. Check migrate, backup, db, redis, web, worker and beat status. If the old revision can read the migrated schema, check out the recorded SHA and run start.sh. Otherwise keep writes paused and use an isolated restore or a forward fix. Retain the failed volume. Do not downgrade migrations automatically.

## Monthly recovery exercise

1. Record the UTC start and intended recovery time. Use a separate machine without external delivery credentials. Restore to empty paths using the same PostgreSQL major and PostGIS version.
2. Copy the last verified base that finished before the target. Verify with pg_verifybackup. Mount its WAL archive read-only. Configure restore_command to copy the requested WAL file from that archive and set recovery_target_time and recovery_target_action to pause. Add recovery.signal, start PostgreSQL and confirm replay reached the target. Promote the isolated copy only after validation. A daily dump via pg_restore into a fresh database is a fallback and may miss the recovery objective.
3. Restore the closest complete corresponding media archive. Check a known upload and the database reference. Inspect pending jobs before starting any workers. Run migration checks, rebuild_search and verify a controlled sign-in, listing, price, map and unpublish. Reconcile queued events and prevent duplicate sends.
4. Record the latest recovered write, media timestamp, elapsed recovery time and observed gaps. Require at most 15 minutes of loss and four hours to recover. For actual cutover, freeze writes, confirm the isolated copy, switch the application and retain the old cluster read-only until reconciliation. Return traffic only after the customer checks pass. Document detection time, recovery, owner and follow-up for every incident.

## Weekly field sample

In Django admin enter one PilotSample for the completed week. Retain source records separately under restricted access. Randomly recheck homes independently of the original reviewer and record unavailable homes. Review whether sampled owner replies addressed the question. For a completed signup cohort, count returners during days 8–14 once per account. Reconcile upheld scams and field spending against the same week's active units. The dashboard hides samples older than a week. Use no synthetic evidence for launch decisions.
