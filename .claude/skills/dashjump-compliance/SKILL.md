---
name: dashjump-compliance
description: Security and personal data rules for dashjump.gg. Use when touching sign-in, sessions, tokens, user records, Steam data, CORS, cookies, uploads, or anything that will face the public.
---

# Security and personal data

The product is not public and has no paying users. New code follows the first list now. The second must hold before it opens.

## Now

- Every query goes through SQLModel or parameters. No string building.
- Every route that returns or changes something personal takes the user from the signed token (`INV-AUTH-001`).
- Sign-in checks Steam's reply with Steam. Never read an id out of a reply that has not been verified.
- Tokens travel in the HttpOnly cookie, not in a URL, a log or a response body.
- Uploads: check type, size and path before use.
- A secret that was exposed is replaced, not just removed.
- Secrets come from the environment. A default that works is a secret in the code.
- Replays, replay addresses and other services' replies are untrusted (`INV-OPS-002`).
- Store only what a feature uses: Steam id, match history, preferences.
- No Steam id or other personal data in logs above DEBUG.

Known gaps, older than this list (2026-12-29); do not copy them:

- `GET /session/current_user/{jwt}` takes the token in its path.
- The `/users` routes look up and create users with no sign-in check.
- `JWT_SECRET_KEY` and `FERNET_SECRET_KEY` have defaults.
- `api/auth.py` logs Steam ids at INFO.

## Before it is public

- HTTPS only, HSTS, `Secure` cookies.
- Content-Security-Policy, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, a strict Referrer-Policy, and CORS limited to our own origin.
- Dependency audits (`npm audit`, `pip-audit`, `cargo audit`) in CI, and sessions that expire.
- CSRF protection on every request that changes something.
- Signing out ends the session on the server.
- Rate limits on our API, and respect for Steam's and the Deadlock API's.
- A privacy policy, a way to delete an account and its data, and a stated retention period. European coaches make GDPR apply.
- Steam's Web API terms checked, with any attribution they ask for.

SOC 2 and formal audits are for selling to organizations. Not now.

## For reviewers

Critical: a query built from text, a personal route without a check, a secret in code, a token in a URL, a request that lets a caller choose the address we fetch. Warning: anything in the second list that a change makes worse.
