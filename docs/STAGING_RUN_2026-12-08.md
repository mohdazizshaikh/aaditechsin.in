# Aaditechs staged release verification: December 8, 2026 IST

**Source under test:** V10.8F candidate commit `19472de9811e1c41c6fed00306e68a2210bb6e2b`, [PR #111](https://github.com/mohdazizshaikh/aaditechsin.in/pull/111) (not merged), [GitHub source CI](https://github.com/mohdazizshaikh/aaditechsin.in/actions/runs/45924171700).

**Environment:** password-protected Hostinger staging, separate staging webroot and MySQL database. Staging-only authentication and no-index rules intentionally differ from repository webroot configuration. No production change.

## Hosted acceptance (61 passing checks in the expanded test)

- PHP 8.2 connected to the isolated MySQL database with all 49 expected tables.
- 14 service pages returned HTTPS success after authentication. This is route/content smoke, not visual mobile acceptance.
- Verified that anonymous requests are denied and private configuration cannot be opened over HTTP.
- Owner and partner signed in using disposable accounts. A consented synthetic enquiry was saved once, displayed to the owner, and qualified. No-consent and cross-origin requests were refused.
- Owner created and assigned a synthetic case. Invalid CSRF and partner attempts to access owner actions were refused.
- Work was blocked before approval. Approval without evidence was denied, valid recorded evidence advanced the case, and changing an approved quote without reopening approval was refused. The approved partner could complete the case.
- Customer tracking displayed only limited status. Rotating the link revoked the prior token, and expiry was enforced. Disabling the partner revoked its session.
- No email queued. Test job, accounts and records removed; independent database inspection showed zero leads, partners, cases, case audit and outbox rows. Private redacted evidence retained; default feature flags restored. The 61 checks include the original core flow; do not add the older 28-check count to them.

## What this does not prove

| Gate | Status |
|---|---|
| R02 release approval and merge | Open; no merge or production deployment |
| R04–R05 database and private-media restore | Skipped at owner request for this round; not verified |
| R06–R08 privacy, routes and lead workflow | Core hosted checks passed; privacy sign-off, responsive UI and advanced follow-up still open |
| R09–R13 mail, Telegram, communications, OAuth and social | Relevant code/fixtures exist; actual endpoints and business accounts need separate acceptance |
| R14–R18 local AI/GPU, Search Console, competitor and tender providers | Code/fixtures do not prove authorized real inference, credentials or data-source behavior |
| R19–R20 scheduling, recovery, production sign-off | Open; no temporary staging test cron remains |

## Offline UI test

The new suite reproduced a real 320 px homepage overflow (510 px scroll width). A high-specificity desktop footer grid was overriding the mobile layout. The CSS fix keeps four columns on desktop, two at tablet widths, and one on phones. The full 60 route/viewport checks passed in local Chromium after the fix. Only the tested stylesheet patch was applied to Hostinger staging; it was reopened and compared to the tested file. The rest of the deployed candidate was not replaced. This is browser-engine coverage, not a physical iPhone test.

`tests/browser_smoke.py` serves the actual public webroot on an ephemeral localhost port, rather than inlining scripts and styles. It checks four viewport widths, the 14 dedicated services, menu/filter interactions, the guided chat and AV planner in demo mode, and blocks non-GET requests and external browser navigation during the suite. It does not run PHP or collect customer data.

Run with Python 3 and Playwright:
```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright==1.65.3
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser_smoke.py
```
Set `CHROMIUM_PATH` to use an existing compatible Chromium executable. This is a separate source-development test, not evidence for a hosted browser, an iPhone or a live provider.


## Next acceptance, without the restore rehearsal

Run provider gates one at a time. Use the isolated staging host and synthetic records only; do not enable integrations on the public site.

| Order | Verify | Evidence needed to mark complete |
|---|---|---|
| 1 | R08: Hosted follow-up review | Owner can create and resolve a synthetic reminder; duplicate/stale requests are refused; partner cannot open the owner page; no customer contact is queued. |
| 2 | R09/R19: Owner notifications and private cron | With a dedicated test bot/private test chat and test inbox, confirm one synthetic event reaches the approved destinations and appears in the delivery ledger. Verify queue retry and dry-run before enabling any periodic schedule. |
| 3 | R10–R13/R16: Provider authorization | Verify least-privilege access to the correct Gmail, communications, social or Search Console test identity; confirm receipt or read-only result independently; don't publish publicly or contact a real customer as a test. |
| 4 | R14–R15: Local AI and GPU | Run one inference against the owner's Ollama runtime and one native media candidate on the authorized GPU; verify the artifact and private import. A fixture is not a model run. |
| 5 | R17–R18: Discovery | Ingest approved competitor/tender sources read-only; confirm deduplication, amendment tracking and the owner's private review queue. |

See [lead review procedure](V108E_LEAD_INTELLIGENCE.md), [notification worker](NOTIFICATION_OPERATIONS.md), and [staging acceptance](STAGING_ACCEPTANCE.md) for existing commands and setup. Keep credentials in private configuration, not in a chat, issue, report or Git. R04–R05 remain unverified; skipping them is not production sign-off.

## Latest local verification

- Local PHP 8.4 lint: 228 files passed; 52 PHP rule suites passed.
- Disposable MariaDB 11.8 + PHP HTTPS-simulated application test passed, including new owner lead follow-up coverage: paused state, owner/partner/guest and CSRF boundaries, stale/replay protection, qualification, reminder completion, no PII in the review, and no notification queued by an internal reminder.
- Six focused database suites passed: lead intelligence, inquiry queue, communications auto-review, tender intelligence, OAuth health and reconciliation. The existing fake SMTP test passed retry, dead-letter, owner requeue and simulated success without contacting a mail server.
- Eighteen Python suites and the Node service-brief test passed, including synthetic PNG/MP4 rendering and native candidate encode. These do not establish native model inference, external providers, or hosted lead reminder acceptance.
- Fresh Chromium run: 60 route/viewport validations passed. The new release package workflow depends on the browser job as well as the two existing CI jobs; this dependency and YAML were verified locally.
