# Event Platform – Project Context

**Last updated:** 23 December 2026  
**Last development checkpoint:** 23 December 2026  
**Last documented published release:** v1.2.0  
**Current focus:** Observe ntfy cache results during the next ordinary
notification and design Daily reconciliation for unresolved Floorball
outcomes, including delayed WO registration.

## 1. Purpose and source of truth

Event Platform monitors external event data, detects relevant changes,
maintains persistent state and sends notifications.

GitHub is the authoritative source of truth.

ChatGPT Project sources and attachments are not automatically
synchronized with GitHub.

At session start, establish whether PROJECT_CONTEXT.md is the current
GitHub version. Request updated files when freshness is uncertain.

Follow docs/ways-of-working.md. Read relevant repository documentation
and source files before proposing changes.

Request required files incrementally. Do not request files again when
their current contents have already been supplied.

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
- live_dispatch.py
- event_platform_live_dispatch.py

Persistent files:

- config.yml
- state.json
- match_registry.json
- live_dispatch_schedule.json

Preserve existing state, Watch identities and historical records.

Subsequent Floorball development has not been included in a confirmed
new published release. The last documented release remains v1.2.0.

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
server-adjusted milliseconds, a fresh UUID nonce and the SHA-256
hash of the request body.

Supported resources are individual matches and competition match
lists. Unexpected API roots, unsupported resources, redirects and
invalid handshake data are rejected.

No personal iBIS login or copied browser credentials are required.

Real-data acquisition and production workflows were verified after
recovery on 11 November.

Historical state, received notifications and workflow evidence from
27 November and 4 December demonstrate active-match processing.
Complete end-to-end notification visibility remains unresolved.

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

The former --with-deps installation stalled while downloading Ubuntu
packages.

A Daily failure was fixed on 19 November by moving Git identity
configuration into an unconditional step.

Previously, unchanged golf state could skip identity setup, causing
Discovery persistence to fail.

Manual production verification persisted one registry change
successfully on the first attempt.

### Live dispatch gate

cron-job.org continues to dispatch every five minutes from 06:00 to
23:55, but now triggers:

.github/workflows/live-dispatch.yml

The lightweight dispatcher checks match_registry.json and
live_dispatch_schedule.json. It does not install dependencies or
Chromium, access sport sources or ntfy, or modify state and Git
persistence.

It starts the heavy Live workflow only when at least one event window
is active.

For Floorball, the active window is:

- 15 minutes before scheduled match start; through
- three hours after scheduled match start.

Completed, cancelled and postponed matches are excluded.

Golf event windows are supported by live_dispatch_schedule.json but
are currently disabled until a future golf event is configured.

### Live monitoring

Workflow: .github/workflows/live.yml  
Entry point: event_platform_live.py

Live performs connector acquisition, notification publishing and
state persistence only after dispatch by the lightweight gate.

The former direct external Live dispatch was replaced on
23 December 2026.

Verification:

- 122 Floorball regression tests passed.
- A no-event dispatcher run returned should_dispatch=false and did
  not start Live.
- A controlled dispatcher run successfully started live.yml with the
  workflow GITHUB_TOKEN.
- cron-job.org accepted the new dispatcher endpoint with HTTP 204.
- The first external dispatcher run returned should_dispatch=false,
  reasons=none and skipped Live.

The fine-grained GitHub token was renewed for 90 days and both cron
jobs were updated on 30 November. The exact expiration date is not
recorded here. Check GitHub settings when renewal is needed.

Never record token values in documentation or logs.

## 5. Current incident: notification absent after ntfy acceptance

### 27 November incident

MatchID: 1750741  
Match: Tyresö Trollbäcken IBK – Salems IF  
Final result: 11–1

The supplied app history shows the 9–1 notification followed by the
final-result notification. The intermediate notification containing
the 10–1 and 11–1 goals is absent.

The state transition, formatter behavior and successful Live run were
verified. Historical logs predate publishing-receipt diagnostics and
cannot establish what ntfy accepted.

### 4 December incident

MatchID: 1750747  
Match: Tyresö Trollbäcken IBK – IFK Haninge

The opponent's 4–1 goal at P1 15:27 is absent from the supplied ntfy
app history.

Verified evidence:

- Commit 6c29ece represented score 4–0.
- Commit efdfc36 saved the 4–1 event as event ID 10045012.
- Live run #12383 ran from 20:10:36 to 20:11:14
  Europe/Stockholm and created commit efdfc36.
- The formatter's expected 4–1 notification is 115 UTF-8 bytes.
- The Live log recorded sending 115 bytes, HTTP 200 and a returned
  ntfy message ID.
- State persistence completed after the ntfy request.

This proves that Event Platform retrieved, formatted and published the
4–1 update to ntfy successfully. It does not prove that the message
was retained, delivered to, or displayed by the phone app.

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

- cache_record=found
- cache_record=not_found
- cache_record=unverified

A cache lookup error cannot stop notification publishing or state
persistence. Topic names and message contents are not logged.

Verification:

- Focused offline checks passed for receipt parsing, missing receipt
  data and HTTP errors.
- Existing golf regression checks passed.
- 122 Floorball regression tests passed.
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

The cause remains unresolved. Do not assume it shares a cause with
the 27 November or 4 December incidents.

### WO match awaiting source resolution

MatchID 1703604  
Match: Tyresö Trollbäcken IBK (A) – IBK Bandhagen  
Scheduled start: 20 December 2026, 14:45

The opponent did not appear. A pre-match baseline was saved, but iBIS
had not yet registered a result, cancellation or postponement as of
23 December.

The manual Floorball Daily Discovery run found 31 registry entries
and zero required changes.

Do not manually close the match, recreate its baseline or send
historical notifications.

The Live dispatch gate no longer starts heavy Live processing after
the normal three-hour event window. Daily reconciliation of delayed
outcomes, including WO, remains to be designed.

### Reliability limitations

- One connector failure can fail an entire workflow.
- Late first-observation recovery is not implemented.
- Overdue matches have no automatic expiration rule in the existing
  Live selector.
- The formatter detects new event IDs but does not announce later
  detail changes to an existing event ID.
- Corrected or deleted events require further evaluation.
- Notification delivery and Git persistence are not transactional.
- Exactly-once notification delivery is not guaranteed.

### Missed-match administrative closure

MatchID 1750719, missed on 6 November, was explicitly closed by
setting monitoring_status to completed.

No final snapshot was added and no historical notification was sent.
This was an administrative exception, not successful monitoring.

Do not reactivate this match or recreate its baseline.

### Deferred maintenance

The backlog includes:

- Daily reconciliation for unresolved Floorball outcomes.
- Define notification policy for delayed WO outcomes.
- Configure future Golf event windows before re-enabling Golf Live
  monitoring.
- Review resource reduction after normal event use.
- Review obsolete manual Watches and unused modules.
- Reconcile historical design documentation where necessary.

No connector, notification, state-persistence or Daily scheduling
behavior was changed by the Live dispatch-gate implementation.

## 8. Documentation checkpoint

Documentation reconciliation was completed on 22 December 2026.

On 23 December:

- Historical workflow consolidation was completed and regression
  verified.
- Event-gated Live monitoring was implemented and production-dispatch
  verified.
- D034 records the scheduling decision.
- docs/backlog.md records completed Phase 1 and remaining work.

The permanent ChatGPT Project Source currently cannot be reliably
replaced from this Work interface. The current GitHub version must
therefore be attached or pasted at the start of a new development
session until a supported update path is available.

Do not claim that Project Sources were refreshed unless their current
contents have been directly confirmed.

## 9. Next session

Recommended engineering goal:

Design and implement Daily reconciliation for unresolved Floorball
matches outside their normal Live window, starting with the WO case
for MatchID 1703604.

Requirements:

- Read the official source once per day.
- Do not revive continuous five-minute Live processing.
- Do not create a late baseline.
- Do not replay historical events.
- Decide explicitly whether a delayed final WO outcome should notify.
- Preserve state, registry ownership and historical records.

Separately, observe the next ordinary notification and inspect its
cache result.

For any future reported missing notification, retain:

- the GitHub Actions run URL;
- the relevant state transition;
- the expected payload byte count;
- the ntfy HTTP status;
- the ntfy message ID; and
- the cache-result log line.

Do not send artificial phone notifications or replay historical events
without explicit agreement.

Preserve the distinction between:

- Data acquisition and persistence.
- Notification formatting.
- ntfy server acceptance.
- ntfy cache confirmation.
- Delivery and visibility in the phone app.

Do not mark any missing-notification incident resolved until the
remaining delivery failure point is established.
