# Event Platform Architecture

## Purpose

Event Platform monitors external event data, detects relevant changes,
stores the latest known state and sends notifications.

Golf was the first use case. Swedish Floorball monitoring was later
added through iBIS.

The platform remains independent of any individual sport, source or
notification presentation. Source-specific logic is isolated in
connectors and formatters.

GitHub is the authoritative source of truth.

## Release and implementation status

The last documented published production release is **v1.2.0**.

Floorball automation and iBIS v2 authentication recovery are
implemented in the repository but have not been included in a
confirmed new published release.

Current operational status, incident evidence and outstanding work are
recorded in:

- `PROJECT_CONTEXT.md`
- `docs/backlog.md`

This document describes the implemented architecture. It does not
replace the current handover or the backlog.

## Architecture principles

1. The core remains independent of source-specific acquisition logic.
2. Connectors own acquisition and normalization.
3. Connectors expose `fetch_snapshot(watch)`.
4. Watches have stable technical identities.
5. Connector-specific settings belong in `watch["source"]`.
6. Notification formatting is separate from acquisition.
7. Scheduling remains external to the platform.
8. Persistent state preserves unrelated Watches.
9. Discovery and Live monitoring have separate responsibilities.
10. Discovery must not overwrite Live-owned lifecycle fields.
11. Existing production monitoring is protected during development.
12. Automated tests and real-world evidence serve different purposes.

## High-level flow

External cron-job.org trigger
    -> lightweight Live dispatch decision
    -> when an event window is active:
        -> Watch configuration or match registry
        -> connector selection
        -> external data acquisition
        -> normalized snapshot
        -> change detection
        -> notification formatting
        -> ntfy publishing
        -> state persistence
        -> subscriber devices

Persistent files:

- `state.json` stores monitoring snapshots.
- `match_registry.json` stores discovered Floorball matches and
  monitoring lifecycle information.

GitHub Actions executes the platform.
cron-job.org triggers the production workflows.

## Watches and connectors

A Watch contains:

- `id`
- `name`
- `connector`
- `mode`
- `source`

The Watch ID is its stable persistent identity.

Human-readable names and source configuration can change without
creating a new persistent identity.

All connectors expose:

    fetch_snapshot(watch)

A connector:

1. Reads its source-specific configuration.
2. Acquires data from the external source.
3. Identifies the requested entity.
4. Normalizes the observation.
5. Returns a snapshot or `None`.

Connectors do not own scheduling, change detection, Git persistence
or notification delivery.

Implemented connectors:

| Connector | Source | Primary mode |
| --- | --- | --- |
| `sgf_ranking` | Swedish Golf Federation ranking | Daily |
| `golfbox_leaderboard` | GolfBox leaderboards | Live |
| `tournytt_api` | Tournytt leaderboard data | Live |
| `ibis_floorball` | Swedish Floorball match data | Live |

## Golf connectors

### GolfBox

Implementation:

    connectors/golfbox_leaderboard.py

GolfBox uses Playwright and Chromium.

The connector supports changing leaderboard presentation, including
pre-start observations, player-name formats, multiple classes,
hole-by-hole scoring, multi-round competitions and final results.

Chromium is required in GitHub Actions for this connector.

### Tournytt

Implementation:

    connectors/tournytt_api.py

Tournytt uses structured leaderboard data from its SSE-based source.

The connector normalizes the watched player's position, score,
to-par, played holes, competition class and status.

### SGF Ranking

Implementation:

    connectors/sgf_ranking.py

SGF Ranking supports Daily monitoring of Swedish Golf Federation
ranking information.

## iBIS Floorball connector

Implementation:

    connectors/ibis_floorball.py

Shared access client:

    ibis_client.py

The shared client owns temporary v2 sessions, authentication and
signed read-only requests.

The verified access flow is:

1. GET `/v2/api/auth/startkit`
2. POST `/v2/api/auth/handshake`
3. Signed GET requests under `/v2/api/public/`

The same HTTP session retains the session cookie.

Signed requests use:

- Bearer authorization.
- `X-Signature`.
- `X-Timestamp`.
- `X-Nonce`.

The signature is HMAC-SHA256 using the UTF-8 session secret returned
by the handshake. The canonical request contains the HTTP method,
pathname and query string when present, server-adjusted timestamp,
fresh UUID nonce and SHA-256 hash of the request body.

Supported resources are:

- Individual matches.
- Competition match lists.

The client validates API roots, handshake data and resource paths. It
rejects redirects, unexpected API roots, unsupported resources and
unsuccessful responses.

No personal iBIS login or copied browser credentials are required.

The Floorball connector normalizes:

- Match identity and competition.
- Home and away teams.
- Team IDs and MatchTeamIDs.
- Match datetime and status.
- Scores and final-result indicator.
- Registered events.
- Player, assist and penalty information.

The connector does not format notifications.

## Automatic Floorball Discovery

Primary components:

- `floorball_discovery.py`
- `floorball_discovery_changes.py`
- `floorball_registry.py`
- `floorball_registry_merge.py`
- `floorball_git_persistence.py`

Discovery retrieves competition match lists through the shared iBIS
client, filters configured teams' relevant matches and calculates
changes to the registry.

Discovery does not:

- Send notifications.
- Activate monitoring.
- Update monitoring completion.
- Modify state snapshots directly.

Discovery owns:

- Match identity.
- Team and competition information.
- Scheduled start time.
- Source scheduling status.

## Match registry

Persistent file:

    match_registry.json

The registry stores discovered matches independently of monitoring
snapshots.

Entries are keyed by stable iBIS MatchID.

The registry contains:

- Match identity.
- Scheduling information.
- Team and competition information.
- Monitoring lifecycle information.

Ownership is explicit:

| Owner | Fields |
| --- | --- |
| Discovery | Match identity, scheduling, team and competition data |
| Live | Monitoring lifecycle and completion |

Discovery must not reactivate completed matches or overwrite
Live-owned lifecycle state.

## Automatic Live match selection

Implementation:

    floorball_match_selection.py

The selector reads the registry and returns eligible runtime Watches.

The normal activation window begins 15 minutes before scheduled
match start.

Selection excludes:

- Completed matches.
- Cancelled matches.
- Postponed matches.

Multiple matches may be eligible simultaneously.

Current limitations:

- Overdue matches have no automatic expiration rule.
- Recovery after an outage requires an explicit design.
- A late first observation containing match activity is rejected
  rather than silently used as a baseline.

## Runtime Watch preparation

Components:

- `floorball_live.py`
- `floorball_watch_merge.py`

Runtime preparation:

1. Loads the persistent registry.
2. Selects eligible Floorball matches.
3. Generates Floorball Watches using
   `floorball-match-{match_id}`.
4. Merges them with configured non-Floorball Live Watches.

The merge preserves configured GolfBox and Tournytt Watches, excludes
Daily Watches and excludes obsolete manually configured Floorball
Watches.

It does not modify its inputs and prevents duplicate Watch IDs.

## Lightweight Live dispatch

Implementation:

    live_dispatch.py
    event_platform_live_dispatch.py
    live_dispatch_schedule.json
    .github/workflows/live-dispatch.yml

cron-job.org dispatches the lightweight workflow every five minutes.

The dispatcher reads the persistent Floorball match registry and the
explicit Live dispatch schedule. It does not install dependencies or
Chromium, acquire source data, publish notifications, modify state or
perform Git persistence.

For Floorball, a match is active from 15 minutes before scheduled
start until three hours after scheduled start. Completed, cancelled
and postponed matches are excluded.

Golf event windows are supported by the schedule file but are
currently disabled until a future competition is configured.

When one or more event windows are active, the dispatcher starts the
existing heavy Live workflow through GitHub workflow_dispatch.


## Monitoring engines

### Generic watcher

Implementation:

    watcher.py

The generic watcher supports:

- Configuration loading.
- Connector selection.
- Daily and Live modes.
- Optional `WATCH_ID` filtering.
- Snapshot comparison.
- Notification formatting and publishing.
- State persistence.

Daily monitoring continues to use this generic flow.

### Automatic Live runner

Implementation:

    event_platform_live.py

The production Live runner:

1. Loads configured Watches.
2. Prepares dynamic Floorball runtime Watches.
3. Reads existing monitoring state.
4. Retrieves current observations.
5. Detects changed snapshots.
6. Formats and publishes notifications.
7. Collects changed state entries.
8. Persists state through Git.
9. Marks completed Floorball matches.

It does not require hard-coded match IDs.

## Baselines and change detection

For Daily monitoring, the first observation establishes a baseline
without notification.

For existing golf Live monitoring, a first valid observation can
generate a notification.

For Floorball, a pre-match first observation establishes a baseline
without notification.

If a newly selected Floorball match already contains activity or a
final result, the Live runner raises an error. It does not silently
discard historical activity by creating a late baseline.

Floorball notification formatting compares current event IDs with
previously saved event IDs.

Previously unseen event IDs are treated as new.

Multiple new events can be included in one notification.

Later changes to scorer, assist or other details on an existing event
ID are not currently announced.

## Notification formatting and publishing

Formatting is implemented in:

    notification_formatters.py

ntfy is the current notification provider.

Floorball notifications can include:

- Match identity and score.
- Match-status changes.
- Period start and end.
- Goals and penalties.
- Final result.
- Followed-team player and assist details.
- Highlighted-player goals, assists and penalties.

Regular goals use iBIS event type 1.

Empty-net goals use event type 12 and are labelled `(tom bur)`.

`watcher.send_ntfy` publishes the formatted message and logs:

- UTF-8 payload byte count.
- HTTP response status.
- Returned ntfy message ID, when available.

After a valid message ID is returned, it performs a non-blocking
read-after-write lookup for that exact ID in ntfy's message cache.

The result is logged as found, not found or unverified. Cache lookup
errors do not interrupt notification publishing or state persistence.

Topic names and message contents are not logged.

An ntfy HTTP 200 response proves server acceptance. It does not prove
server-side retention, delivery to subscriber devices or visibility
in the phone app.

Topic names and message contents are not logged.

## Monitoring state

Persistent file:

    state.json

Each Watch is stored under its stable Watch ID.

State entries contain:

- Serialized normalized snapshot.
- Normalized snapshot fields.

The persisted state enables independent GitHub Actions executions to
detect changes.

## Git persistence

The Live runner persists changed Watch entries against the latest
repository state.

It preserves unrelated entries and uses optimistic same-Watch checks
to reject stale updates instead of overwriting newer observations.

Normal completion persists:

- The final snapshot in `state.json`.
- The completed lifecycle status in `match_registry.json`.

Both changes are included in one Git commit.

The persistence implementation refreshes its disposable GitHub
Actions checkout and can use `git reset --hard` during that refresh.

Do not run this persistence code in a working directory containing
user changes.

## Notification and persistence limitation

Notifications are published before the corresponding Git update is
committed.

Therefore:

- A notification can succeed while state persistence fails.
- A later execution can repeat that notification.
- Exactly-once notification delivery is not guaranteed.

ntfy publishing and Git persistence are independent operations.

Any stronger delivery coordination requires a deliberate design and
evidence that it addresses an observed failure mode.

## Workflows and scheduling

### Daily workflow

File:

    .github/workflows/daily.yml

Documented external schedule:

    08:00 Europe/Stockholm

Responsibilities:

1. Run Daily golf monitoring.
2. Persist changed golf state when required.
3. Run Floorball Discovery.
4. Persist registry changes when required.

### Live workflows

Lightweight dispatch workflow:

    .github/workflows/live-dispatch.yml

Heavy monitoring workflow:

    .github/workflows/live.yml

Production entry point:

    event_platform_live.py

cron-job.org dispatches the lightweight workflow every five minutes
from 06:00 to 23:55 Europe/Stockholm.

The heavy Live workflow runs only when the dispatcher identifies an
active Floorball or configured Golf event window.

### Concurrency

Participating workflows use the GitHub Actions concurrency group:

    event-platform-state

With:

    cancel-in-progress: false

Git conflict checks and persistence retries provide additional
protection.

### Runtime dependencies

Daily and heavy Live use:

- Python 3.11.
- Project Python requirements.
- Playwright.
- Chromium.

The lightweight Live dispatcher uses only the checked-out repository
and Python standard library. It does not install project dependencies
or Chromium.

## Testing and verification

The permanent consolidated regression workflow is:

    .github/workflows/test-regression.yml

It runs golf regression checks and discovers:

    tests/test_floorball_*.py

Coverage includes:

- iBIS authentication and request signing.
- Discovery and registry ownership.
- Match selection and Watch merging.
- Notification formatting.
- Live integration.
- Git persistence.
- Atomic final-state and completion persistence.
- Live dispatch-window decisions for Floorball and future Golf events.

The latest documented regression result is:

- 122 Floorball tests passed.
- Golf regression checks passed.

Automated tests do not establish end-to-end notification visibility.
Real match evidence and incident records are tracked in
`docs/backlog.md`.

## Operational safeguards

During active events:

- Avoid nonessential production changes.
- Preserve historical state and completed-match records.
- Do not create duplicate monitoring Watches.
- Do not replay historical notifications without explicit agreement.
- Verify the relevant GitHub Actions workflow after external
  scheduler dispatch.
- Distinguish source acquisition, formatting, server acceptance and
  subscriber-app visibility.

## Related documentation

- `PROJECT_CONTEXT.md` – current status and handover.
- `README.md` – project overview and operation.
- `docs/decisions.md` – architectural and operational decisions.
- `docs/backlog.md` – incidents and outstanding work.
- `docs/ways-of-working.md` – development procedures.
- `docs/design-v1.2.md` – connector design history.
- `docs/design-floorball.md` – original Floorball investigation.
- `docs/design-floorball-automation.md` – automation design history.
