# Module: identity

**Owns:** users, auth methods, sessions, phone OTP, role profiles, consents.
**Phase:** MVP.

**Built (14 Dec 2026):** `Account` (public id, phone, names in Latin and Bangla script, sign-up answers, consent time) beside Django's user, `Preferences`, and `CodeChallenge` (a keyed hash of each 6-digit code, 5 minutes, 5 tries then a 5-minute lock, one resend a minute, 5 an hour). Endpoints under `/v1/auth/` and `/v1/me/profile`, `/v1/me/preferences`. The production password hasher is Argon2id. Legacy hashes upgrade on sign-in.

**Google (25 Dec 2026):** `google.py` runs the code flow with PKCE; `SocialLogin` links Google's id for a person to our account; `GET /v1/auth/methods` lists the ways in that are set up (ADR 0014).

**People and roles (25 Dec 2026):** `staff.py` finds people, shows masked contact details, suspends, restores and gives roles; `roles.py` says what each role may do and which console sections it opens. `manage.py make_admin <email>` makes the first admin (ADR 0017). A deleted account is not a suspended one: nobody can restore it.

Code generation and consumption share a PostgreSQL lock per normalized destination, including the first sign-in. Failed guesses commit their decrement before the API returns the error. A transient, expiring broker message carries the challenge ID, code and language. The worker checks the challenge before every handoff so expired, replaced, locked or consumed codes are dropped. Protect broker access. Deploy compatible workers before new API instances.

Run `python manage.py check --deploy` against live settings before exposing sign-in. The local checks cover trusted origin, paired Google credentials, SMTP sender, port, credential pair and one TLS mode. They do not verify real delivery, domain ownership or Google console setup. Test a real sign-in with a controlled account after the owner registers the exact HTTPS callback at `/api/v1/auth/social/google/callback`, publishes the consent configuration and authorizes sender credentials. Never put codes or tokens in evidence.

Google token replies come directly from the fixed HTTPS endpoint. No redirects are followed. This web app accepts only its configured audience and authorized presenter. See [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect) and [Google account verification](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token).

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
