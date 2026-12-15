# Event Platform – Project Context

**Last updated:** 15 December 2026
**Last development checkpoint:** 15 December 2026
**Last documented published release:** v1.2.0
**Current focus:** Investigate ntfy message visibility after server
acceptance

## 1. Purpose and source of truth

Event Platform monitors external event data, detects changes,
maintains persistent state and sends notifications.

GitHub is the authoritative source of truth.

ChatGPT Project sources and attachments are not automatically
synchronized with GitHub.

At session start, establish whether this is the current GitHub
version. Request updated files when freshness is uncertain.

Follow docs/ways-of-working.md. Read relevant repository
documentation and source files before proposing changes.

Request required files incrementally. Do not request files again
when their current contents have already been supplied.

## 2. Current implementation

Implemented connectors:

- sgf_ranking
- golfbox_leaderboard
- tournytt_api
- ibis_floorball

Connectors expose fetch_snapshot(watch).

Automatic Floorball monitoring includes:

- Daily discovery and persistent match registry.
- Dynamic Live Watch selection.
- Activation 15 minutes before scheduled start.
- Multiple simultaneous matches.
- Player-specific notification highlighting.
- Coordinated final-state and registry-completion persistence.

Core files include:

- watcher.py
- notification_formatters.py
- event_platform_live.py
- ibis_client.py
- connectors/ibis_floorball.py
- floorball_discovery.py
- floorball_match_selection.py

Persistent files:

- config.yml
- state.json
- match_registry.json

Preserve existing state, Watch identities and historical records.

Subsequent Floorball development has not been included in a
confirmed new published release. The last documented release
remains v1.2.0.

## 3. iBIS v2 acquisition

The November authentication recovery is implemented.

ibis_client.py owns temporary authentication sessions and request
signing. The connector and Discovery share this client.

Verified flow:

1. GET /v2/api/auth/startkit
2. POST /v2/api/auth/handshake
3. Signed GET requests under /v2/api/public/

The session retains its cookie. Requests use Bearer authorization,
X-Signature, X-Timestamp and X-Nonce.

Signing uses HMAC-SHA256 with the UTF-8 session secret,
server-adjusted milliseconds, a fresh UUID nonce and the
SHA-256 hash of the request body.

Supported resources are individual matches and competition
match lists. Unexpected API roots, unsupported resources,
redirects and invalid handshake data are rejected.

No personal iBIS login or copied browser credentials are required.

Real-data acquisition and production workflows were verified
after recovery on 11 November.

Historical state, received notifications and workflow evidence
from 27 November also demonstrate active-match processing.
Complete notification delivery remains unresolved.

Do not repeat authentication diagnostics without new evidence.

## 4. Scheduling and recent operational maintenance

External scheduler: cron-job.org.
Timezone: Europe/Stockholm.

### Daily

Workflow: .github/workflows/daily.yml
Schedule: 08:00 every day.

Responsibilities:

- SGF Ranking monitoring.
- Golf state persistence when required.
- Floorball Discovery and registry persistence when required.

Chromium installation uses:

python -m playwright install chromium

The former --with-deps installation stalled while downloading
Ubuntu packages.

A later Daily failure was fixed on 19 November by moving Git
identity configuration into an unconditional step.

Previously, unchanged golf state could skip identity setup,
causing Discovery persistence to fail.

Manual production verification persisted one registry change
successfully on the first attempt.

### Live

Workflow: .github/workflows/live.yml
Entry point: event_platform_live.py

Schedule: Every five minutes, 06:00–23:55.

Cron expression:

*/5 6-23 * * *

Daily and Live were last confirmed enabled after scheduler
credential maintenance on 30 November.

The expired fine-grained GitHub token was renewed for 90 days,
and both cron jobs were updated. The user confirmed successful
dispatches and subsequent automatic Live execution.

The exact new token expiration date is not recorded here.
Check GitHub settings when renewal is needed.

Never record token values in documentation or logs.

Scheduling was not changed during the 3 December session.

**Last updated:** 15 December 2026
**Last development checkpoint:** 15 December 2026
**Last documented published release:** v1.2.0
**Current focus:** Investigate ntfy message visibility after server
acceptance

## 6. Diagnostic change and verification – 3 December

watcher.send_ntfy now logs:

- UTF-8 payload byte count before sending.
- HTTP response status.
- Returned ntfy message ID when available.
- A diagnostic message when receipt JSON or its ID is unavailable.

Topic names and message contents are not logged.

The change introduces no additional sends or retries.
Existing HTTP error handling remains in place.
Missing receipt metadata does not turn a successful HTTP
response into a publishing failure.

The user confirmed committing the code change.

Verification:

- Focused offline checks passed for receipt parsing,
  missing receipt data and HTTP errors.
- Existing golf regression checks passed.
- All 112 Floorball regression tests passed.
- Receipt logging was verified during a real Floorball publish on
  4 December, Live run #12383.

The real receipt proves ntfy server acceptance, not end-to-end
delivery or visibility in the phone app.

This is an observability improvement, not a verified fix for the
missing-notification incidents.

## 7. Other unresolved work

### Earlier notification incident

MatchID 1703577, 25 October 2026.

Final state and completion were persisted, but the last two
goal notifications and final-result notification were reportedly
not received.

The cause remains unresolved. Do not assume it shares a cause
with the 27 November incident.

### Reliability limitations

- One connector failure can fail an entire workflow.
- Late first-observation recovery is not implemented.
- Overdue matches have no automatic expiration rule.
- The formatter detects new event IDs but does not announce
  later detail changes to an existing event ID.
- Corrected or deleted events require further evaluation.
- Notification delivery and Git persistence are not transactional.
- Exactly-once notification delivery is not guaranteed.

### Missed-match administrative closure

MatchID 1750719, missed on 6 November, was explicitly closed
by the user by setting monitoring_status to completed.

No final snapshot was added and no historical notification
was sent. This was an administrative exception, not successful
monitoring.

Do not reactivate this match or recreate its baseline.

### Deferred maintenance

The backlog includes:

- Reduce unnecessary Live workflow starts using event schedules,
  while preserving golf monitoring and reliable match activation.
- Inventory redundant historical workflows.
- Review overlapping tests while preserving useful coverage.
- Review obsolete manual Watches and unused modules.
- Reconcile historical design documentation where necessary.

No scheduling optimization or test cleanup was implemented
during this session.

### Workflow inventory – 4 December

A read-only inventory reviewed all 19 GitHub Actions workflows.

Retain daily.yml, live.yml and test-regression.yml as the
production and permanent regression workflows. Retain
floorball-daily-discovery.yml as a read-only real-data diagnostic.
test-floorball-live-selection.yml is optional.

Fourteen historical, duplicated or superseded workflows are
candidates for removal. No workflow, scheduler, state or
production behavior was changed.

The ordinary 4 December notification has now been investigated.
No workflow, scheduler, state or production behavior was changed.

Any workflow cleanup remains a separate task. Preserve all Python
regression tests and run test-regression.yml after a future cleanup.

## 8. Documentation checkpoint

docs/backlog.md was updated on 15 December 2026 with the
27 November and 4 December notification evidence.

This PROJECT_CONTEXT.md records the concise handover from that
investigation.

The permanent ChatGPT Project Source currently cannot be reliably
replaced from this Work interface. The current GitHub version must
therefore be attached or pasted at the start of a new development
session until a supported update path is available.

Do not claim that Project Sources were refreshed unless their
current contents have been directly confirmed.

No architecture change, release publication, state reset or
historical notification replay was performed during this session.

## 9. Next session

Recommended next goal:

Determine whether ntfy offers authoritative server-side message or
delivery evidence that can be correlated with a returned message ID.

For any future reported missing notification, retain:

- the GitHub Actions run URL;
- the relevant state transition;
- the expected payload byte count;
- the ntfy HTTP status; and
- the ntfy message ID.

Do not send artificial phone notifications or replay historical
events without explicit agreement.

Preserve the distinction between:

- Data acquisition and persistence.
- Notification formatting.
- ntfy server acceptance.
- Delivery and visibility in the phone app.

Do not mark either missing-notification incident resolved until the
remaining delivery failure point is established.
