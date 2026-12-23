# Event Platform – Project Context

**Last updated:** 23 December 2026
**Last development checkpoint:** 23 December 2026
**Last documented published release:** v1.2.0
**Current focus:** Evaluate safe reduction of unnecessary Live workflow
starts; notification cache observation awaits the next ordinary
notification.

## 1. Purpose and source of truth

Event Platform monitors external event data, detects relevant
changes, maintains persistent state and sends notifications.

GitHub is the authoritative source of truth.

ChatGPT Project sources and attachments are not automatically
synchronized with GitHub.

At session start, establish whether PROJECT_CONTEXT.md is the
current GitHub version. Request updated files when freshness is
uncertain.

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
from 27 November and 4 December demonstrate active-match
processing. Complete end-to-end notification visibility remains
unresolved.

Do not repeat authentication diagnostics without new evidence.

## 4. Scheduling and operational maintenance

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

A Daily failure was fixed on 19 November by moving Git identity
configuration into an unconditional step.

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

Daily and Live were confirmed enabled after scheduler credential
maintenance on 30 November.

The fine-grained GitHub token was renewed for 90 days and both
cron jobs were updated. The exact expiration date is not recorded
here. Check GitHub settings when renewal is needed.

Never record token values in documentation or logs.

No schedule change was made during the December investigations.

## 5. Current incident: notification absent after ntfy acceptance

### 27 November incident

MatchID: 1750741
Match: Tyresö Trollbäcken IBK – Salems IF
Final result: 11–1

The supplied app history shows the 9–1 notification followed by
the final-result notification. The intermediate notification
containing the 10–1 and 11–1 goals is absent.

The state transition, formatter behavior and successful Live run
were verified. Historical logs predate publishing-receipt
diagnostics and cannot establish what ntfy accepted.

### 4 December incident

MatchID: 1750747
Match: Tyresö Trollbäcken IBK – IFK Haninge

The opponent's 4–1 goal at P1 15:27 is absent from the supplied
ntfy app history.

Verified evidence:

- Commit 6c29ece represented score 4–0.
- Commit efdfc36 saved the 4–1 event as event ID 10045012.
- Live run #12383 ran from 20:10:36 to 20:11:14
  Europe/Stockholm and created commit efdfc36.
- The formatter's expected 4–1 notification is 115 UTF-8 bytes.
- The Live log recorded sending 115 bytes, HTTP 200 and a returned
  ntfy message ID.
- State persistence completed after the ntfy request.

This proves that Event Platform retrieved, formatted and published
the 4–1 update to ntfy successfully. It does not prove that the
message was retained, delivered to, or displayed by the phone app.

The two incidents may share a cause, but that is not established.

Detailed evidence and open investigation steps are recorded in
docs/backlog.md.

## 6. Notification receipt and cache diagnostics

watcher.send_ntfy logs:

- UTF-8 payload byte count before sending.
- HTTP response status.
- Returned ntfy message ID when available.
- A diagnostic message when receipt JSON or its ID is unavailable.

After a valid ntfy message ID is returned, the sender performs a
non-blocking read-after-write cache lookup for that exact ID.

The cache lookup logs one of:

- `cache_record=found`
- `cache_record=not_found`
- `cache_record=unverified`

A cache lookup error cannot stop notification publishing or state
persistence. Topic names and message contents are not logged.

Verification:

- Focused offline checks passed for receipt parsing, missing receipt
  data and HTTP errors.
- Existing golf regression checks passed.
- All 112 Floorball regression tests passed.
- Receipt logging was verified during a real Floorball publish on
  4 December, Live run #12383.
- Cache confirmation behavior was automated-test verified on
  22 December for a cache hit, cache miss, HTTP error, network error
  and missing message ID.

The real receipt proves ntfy server acceptance. A future ordinary
notification is required to verify the cache lookup against ntfy.sh.

Neither a receipt nor a cache hit proves delivery to or visibility in
the phone app.

## 7. Other unresolved work

### Earlier notification incident

MatchID 1703577, 25 October 2026.

Final state and completion were persisted, but the last two goal
notifications and final-result notification were reportedly not
received.

The cause remains unresolved. Do not assume it shares a cause
with the 27 November or 4 December incidents.

### Reliability limitations

- One connector failure can fail an entire workflow.
- Late first-observation recovery is not implemented.
- Overdue matches have no automatic expiration rule.
- The formatter detects new event IDs but does not announce later
  detail changes to an existing event ID.
- Corrected or deleted events require further evaluation.
- Notification delivery and Git persistence are not transactional.
- Exactly-once notification delivery is not guaranteed.

### Missed-match administrative closure

MatchID 1750719, missed on 6 November, was explicitly closed by
setting monitoring_status to completed.

No final snapshot was added and no historical notification was
sent. This was an administrative exception, not successful
monitoring.

Do not reactivate this match or recreate its baseline.

### Deferred maintenance

The backlog includes:

- Evaluate safe reduction of unnecessary Live workflow starts using
  event schedules, while preserving golf monitoring and reliable
  match activation.
- Workflow consolidation was completed on 23 December 2026.
  Historical baseline, standalone iBIS diagnostic and individual
  Floorball test-wrapper workflows were removed. The permanent
  regression workflow remains.
- Review overlapping tests while preserving useful coverage.
- Review obsolete manual Watches and unused modules.
- Reconcile historical design documentation where necessary.

Workflow cleanup was completed on 23 December 2026. Regression run
#14 passed after the removal. No production code, scheduling, state
or notification behavior was changed.

## 8. Documentation checkpoint

Documentation reconciliation was completed on 22 December 2026.

Updated current documentation:

- PROJECT_CONTEXT.md was restored as a complete handover.
- docs/backlog.md was reduced to current priorities while retaining
  incidents, open ideas and relevant historical context.
- README.md was reconciled with current operational status.
- docs/ARCHITECTURE.md was reconciled with the implemented
  architecture and known limitations.
- docs/decisions.md was reviewed; no new decision was made.
- docs/ways-of-working.md was reviewed and remains current.
- Historical design documents were explicitly marked as historical
  records and redirected to current documentation.
- Historical workflow consolidation was completed on 23 December
  2026. `daily.yml`, `live.yml`, `test-regression.yml` and the
  read-only `floorball-daily-discovery.yml` were retained.

No production code, scheduling, state or notification behavior was
changed during this documentation work.

The permanent ChatGPT Project Source currently cannot be reliably
replaced from this Work interface. The current GitHub version must
therefore be attached or pasted at the start of a new development
session until a supported update path is available.

Do not claim that Project Sources were refreshed unless their current
contents have been directly confirmed.

## 9. Next session

Recommended operational goal:

Observe the next ordinary notification and inspect its cache result.

Interpretation:

- `cache_record=found` proves ntfy stored the accepted message in
  its cache; a missing phone-app entry then points beyond the Event
  Platform publishing path.
- `cache_record=not_found` means the accepted message could not be
  read back from ntfy's cache.
- `cache_record=unverified` means the diagnostic could not determine
  cache status without interrupting monitoring.

For any future reported missing notification, retain:

- the GitHub Actions run URL;
- the relevant state transition;
- the expected payload byte count;
- the ntfy HTTP status;
- the ntfy message ID; and
- the cache-result log line.

Do not send artificial phone notifications or replay historical
events without explicit agreement.

Preserve the distinction between:

- Data acquisition and persistence.
- Notification formatting.
- ntfy server acceptance.
- ntfy cache confirmation.
- Delivery and visibility in the phone app.

Do not mark any missing-notification incident resolved until the
remaining delivery failure point is established.
