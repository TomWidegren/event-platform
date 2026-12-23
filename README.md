# Event Platform

Event Platform monitors changing external data, detects relevant
changes, persists the latest known state and sends notifications.

Golf was the first use case. Swedish Floorball monitoring was later
added through iBIS.

The platform separates source acquisition, monitoring, notification
formatting, persistence and scheduling. GitHub is the authoritative
source of truth.

## Current status

Last documented published release: **v1.2.0**.

Floorball automation and the iBIS v2 recovery are deployed but have
not been included in a confirmed new published release.

Implemented capabilities:

- Daily Swedish Golf Federation ranking monitoring.
- Live GolfBox and Tournytt monitoring.
- Automatic Floorball match discovery.
- Persistent Floorball match registry.
- Dynamic Floorball match selection before scheduled start.
- Multiple simultaneous Live Watches.
- Player-specific Floorball notification highlighting.
- Coordinated final-state and match-completion persistence.
- Shared iBIS v2 authentication and signed requests.
- ntfy publishing receipt diagnostics.
- Lightweight event-gated Live dispatch that starts full Live
  monitoring only within active Floorball or configured Golf windows.

Production schedules were last confirmed enabled after scheduler
credential maintenance on 30 November 2026.

Current operational limitation:

- Event Platform correctly published a verified Floorball update to
  ntfy on 4 December 2026, but that message was absent from the
  supplied phone-app history.
- The remaining uncertainty is after ntfy server acceptance:
  server-side retention or delivery, the mobile client, or its
  history display.

See `PROJECT_CONTEXT.md` for the current handover and
`docs/backlog.md` for verified incidents and outstanding work.

## Architecture overview

    Watch configuration
        -> connector
        -> external source
        -> normalized snapshot
        -> change detection
        -> notification formatting
        -> ntfy
        -> subscriber devices

    Persistent state: state.json
    Floorball scheduling registry: match_registry.json
    Execution: GitHub Actions
    External scheduling: cron-job.org

Connectors acquire and normalize source-specific data. The monitoring
layer owns change detection and state. Formatting is separate from
acquisition. Scheduling remains external to the platform.

## Connectors

All connectors expose `fetch_snapshot(watch)`.

| Connector | Purpose | Mode |
| --- | --- | --- |
| `sgf_ranking` | Swedish Golf Federation ranking | Daily |
| `golfbox_leaderboard` | GolfBox competition leaderboard | Live |
| `tournytt_api` | Tournytt leaderboard data | Live |
| `ibis_floorball` | Swedish Floorball match data | Live |

Connector-specific configuration belongs in `watch["source"]`.

### iBIS Floorball

`connectors/ibis_floorball.py` uses `ibis_client.py` for temporary
v2 authentication sessions and signed requests.

The verified flow is:

1. GET `/v2/api/auth/startkit`
2. POST `/v2/api/auth/handshake`
3. Signed GET requests under `/v2/api/public/`

The client validates the API root, handshake data and supported
resource paths. It does not require personal iBIS credentials or
copied browser sessions.

The connector normalizes match identity, teams, score, status, final
result and registered events including players, assists and penalties.

## Floorball automation

Daily Discovery retrieves configured teams' competition matches and
persists eligible upcoming matches in `match_registry.json`.

Live monitoring dynamically selects eligible matches 15 minutes
before scheduled start. Generated Floorball Watch IDs use the form
`floorball-match-{match_id}`.

The Live runner preserves configured golf Watches while excluding
obsolete manually configured Floorball Watches.

Discovery owns match identity and scheduling data. Live owns
monitoring lifecycle and completion state. Discovery must not
reactivate completed matches.

## Scheduling

cron-job.org triggers GitHub Actions through `workflow_dispatch`.

All user-facing times use Europe/Stockholm.

### Daily

Workflow: `.github/workflows/daily.yml`

Documented schedule: 08:00 daily.

Responsibilities:

1. Run Daily golf monitoring.
2. Persist changed golf state when required.
3. Run Floorball Discovery.
4. Persist registry changes when required.

### Live dispatch

cron-job.org dispatches `.github/workflows/live-dispatch.yml` every
five minutes from 06:00 to 23:55.

The lightweight dispatcher reads `match_registry.json` and
`live_dispatch_schedule.json`.

When no event window is active, it ends without external source
requests, ntfy publishing, state persistence, dependency installation
or Chromium installation.

When a window is active, it dispatches
`.github/workflows/live.yml`, whose entry point is
`event_platform_live.py`.

Floorball is active from 15 minutes before scheduled start until
three hours after scheduled start. Completed, cancelled and
postponed matches are excluded.

Golf event windows are supported but currently disabled until a
future competition is configured.

## Persistent data

### state.json

Stores normalized snapshots under stable Watch IDs.

Each entry contains serialized snapshot data and normalized fields.

### match_registry.json

Stores discovered Floorball matches and monitoring lifecycle
information.

Do not delete or reset historical state without explicit agreement.

## Notifications

Formatting is implemented in `notification_formatters.py`.

Floorball notifications can include:

- Match identity and current score.
- Match-status changes.
- Period events.
- Goals and penalties.
- Final results.
- Highlighted player goals, assists and penalties.

New Floorball events are detected by event ID. Later corrections to
an existing event ID are not currently announced.

`watcher.send_ntfy` logs:

- UTF-8 payload byte count.
- HTTP response status.
- Returned ntfy message ID, when available.

An ntfy HTTP 200 response proves server acceptance. It does not prove
delivery to or visibility in the phone app.

## Testing

The permanent consolidated regression workflow is
`.github/workflows/test-regression.yml`.

It runs golf regression checks and discovers
`tests/test_floorball_*.py`.

The latest documented result after iBIS v2 integration is:

- 122 Floorball tests passed.
- Golf regression checks passed.

Historical diagnostics and workflow-cleanup candidates are tracked in
`docs/backlog.md`. Preserve useful Python tests when removing
redundant workflow wrappers.

## Operational safeguards

During active events:

- Avoid nonessential production changes.
- Preserve state and completed-match records.
- Do not create duplicate Watches.
- Do not replay historical notifications without explicit agreement.
- Distinguish source acquisition, notification formatting, ntfy
  server acceptance and phone-app visibility.
- Check the corresponding GitHub Actions result after an external
  scheduler dispatch.

Notifications are currently sent before Git persistence. Exactly-once
notification delivery is not guaranteed.

## Documentation

- `PROJECT_CONTEXT.md` – current status and handover.
- `docs/ARCHITECTURE.md` – implemented architecture.
- `docs/decisions.md` – decisions and rationale.
- `docs/backlog.md` – incidents and outstanding work.
- `docs/ways-of-working.md` – development procedures.
- `docs/design-v1.2.md` – connector design history.
- `docs/design-floorball.md` – initial Floorball investigation.
- `docs/design-floorball-automation.md` – automation design history.

Before a development session, use the current GitHub
`PROJECT_CONTEXT.md`; ChatGPT Project sources are not synchronized
automatically.
