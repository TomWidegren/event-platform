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

```text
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
