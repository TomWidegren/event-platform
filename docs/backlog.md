# Event Platform – Backlog

GitHub is the authoritative source of truth.

Backlog items are not commitments to a particular release unless
explicitly agreed.

**Last updated:** 22 December 2026  
**Last documented published release:** v1.2.0  
**Operational status:** Monitoring remains enabled. Notification
visibility after ntfy server acceptance is under investigation.  
**Current focus:** Resolve documentation reconciliation, then
establish the remaining ntfy delivery failure point.

## 1. P0 – Notification visibility after ntfy server acceptance

**Status: Open. Event Platform publishing is verified for one
recurrence; end-to-end visibility remains unverified.**

### Incident – 25 October 2026

MatchID: 1703577  
Match: Tyresö Trollbäcken IBK (A) – Älta IF A  
Final result: 11–5

Observed:

- Notifications worked earlier in the match.
- The last received notification referred to 10–4.
- The final two goals and final-result notification were reportedly
  not received.
- Final state was persisted.
- has_final_result was true.
- match_status was 4.
- Registry monitoring_status was completed.

The relevant Live logs, final-state transition and available ntfy
evidence have not yet been correlated.

### Incident – 27 November 2026

MatchID: 1750741  
Match: Tyresö Trollbäcken IBK – Salems IF  
Final result: 11–1

Verified evidence:

- Commit 6653b4e saved the transition from 9–1 to 11–1.
- Both goals arrived in one observation with scorer names.
- The 11–1 goal included an assist name.
- The 10–1 goal had no assist recorded in the saved source data.
- The historical formatter would include both new goals in one
  notification.
- Live run #11221, starting at approximately 21:20
  Europe/Stockholm, completed successfully and persisted the
  observation.
- The supplied app history shows the 9–1 notification followed by
  the final-result notification; the intermediate notification is
  absent.
- Commit f444940 subsequently saved match completion.
- Both goals were already present before that final observation.

### Incident – 4 December 2026

MatchID: 1750747  
Match: Tyresö Trollbäcken IBK – IFK Haninge

The opponent's 4–1 goal at P1 15:27 was absent from the supplied
ntfy app history.

Verified evidence:

- State commit 6c29ece represented score 4–0.
- Commit efdfc36 saved event 10045012: opponent goal at P1 15:27,
  score 4–1.
- Live run #12383 ran from 20:10:36 to 20:11:14
  Europe/Stockholm and created commit efdfc36.
- The run logged `ntfy: sending bytes=115`, `ntfy: HTTP 200` and a
  returned ntfy message ID.
- The formatter's expected 4–1 notification is exactly 115 UTF-8
  bytes and contains the missing goal.
- State persistence completed successfully after the ntfy request.

### Current conclusion

For the 4 December incident, Event Platform:

- selected the match;
- retrieved the new event;
- formatted the correct notification;
- received ntfy server acceptance; and
- persisted the resulting state.

The remaining uncertainty is after ntfy server acceptance:
server-side retention or delivery, the mobile client, or its
history display.

The three incidents may share a cause, but this is not established.

### Next steps

#### Next steps

- [x] Add a non-blocking read-after-write ntfy cache lookup using
      the returned message ID.
- [x] Verify cache confirmation behavior through the permanent
      regression workflow.
- [ ] Observe the cache result during the next ordinary notification.
- [ ] Correlate the 25 October incident with its Live logs and
      state transition.
- [ ] Compare future evidence with all three incidents before
      assuming a shared cause.
- [ ] Decide whether a product change is justified only after the
      end-to-end failure point is established.

No artificial phone notifications or historical-event replays may
be sent without explicit agreement.

## 2. P1 – Complete operational Floorball acceptance

**Status: Partially verified.**

The iBIS v2 client, Discovery, dynamic match selection, state
persistence and real match processing have all been observed.
Complete end-to-end notification visibility remains unresolved.

Acceptance evidence to retain or establish:

- [ ] Observe a scheduled Daily execution and its corresponding
      GitHub Actions result.
- [ ] Confirm automatic Floorball activation before an ordinary
      future match.
- [ ] Confirm pre-match baseline behavior.
- [ ] Compare live observations with official match events.
- [ ] Confirm final snapshot and completed registry status.
- [ ] Confirm that notifications are neither missing nor duplicated.
- [ ] Observe qualifying highlighted-player goal, assist and
      penalty events when they occur.
- [ ] Further verify empty-net goal formatting.

Avoid nonessential production changes during an active match.

## 3. P1 – Reliability and recovery

### Notification delivery and persistence coordination

**Status: Known limitation.**

Notifications are sent before Git persistence.

Delivery can succeed while persistence fails, resulting in a
duplicate notification on a subsequent execution. Exactly-once
delivery is not guaranteed.

Potential future improvements:

- [ ] Persistent notification identifiers.
- [ ] Delivery coordination.
- [ ] Outbox or equivalent design.
- [ ] Explicit retry and duplicate-handling policy.

Do not design or implement this until the current ntfy visibility
investigation establishes the actual failure point.

### External API failure isolation

**Status: Not implemented.**

Evaluate:

- [ ] Bounded retries and backoff.
- [ ] Failure classification.
- [ ] Clearer diagnostics.
- [ ] Preservation of last valid state.
- [ ] Alerts for repeated failures.
- [ ] Isolation of unrelated Watches and connectors.

Retries are not a solution to persistent authorization failures.

Allowing golf to continue independently during Floorball failures
requires an explicit design decision.

### Late first-observation recovery

**Status: Not implemented.**

The runner rejects a first Floorball observation containing
activity or a final result.

Evaluate:

- [ ] Safe recovery baselines.
- [ ] Historical-event handling.
- [ ] Explicit notification behavior.
- [ ] Reconciliation after outages.

The manual closure of match 1750719 is not a general recovery
implementation.

### Overdue match expiration

**Status: Not implemented.**

An overdue match remains eligible until completed, cancelled or
postponed.

- [ ] Design recovery and expiration rules before changing
      selection.

Do not silently discard delayed matches or historical state.

### Corrected and deleted events

**Status: Not implemented.**

The formatter detects previously unseen event IDs. Later changes to
scorer or assist details on an existing ID are not announced.

- [ ] Evaluate corrected event details.
- [ ] Evaluate deleted events and corrected scores.
- [ ] Evaluate source revisions and notification implications.

This limitation is not the established cause of the documented
missing-notification incidents.

### Concurrent monitoring

**Status: Partially addressed.**

Implemented:

- Shared workflow concurrency group.
- Git retries.
- Optimistic same-Watch checks.
- Preservation of unrelated state.

Remaining:

- [ ] Verify realistic overlapping executions.
- [ ] Improve conflict diagnostics and recovery behavior.

### iBIS source model

- [ ] Verify interpretation of timestamps without UTC offsets.
- [ ] Verify provisional cancellation and abandonment fields.
- [ ] Document the complete relevant event-type model.

## 4. P2 – Operations, maintenance and release

### Scheduler credentials and operations

The GitHub scheduler token was renewed and both cron-job.org jobs
were updated on 30 November 2026.

- [ ] Check the actual expiration date in GitHub settings before
      the next renewal.
- [ ] Renew deliberately before expiration.
- [ ] Update both external jobs.
- [ ] Verify dispatch and corresponding workflow execution.
- [ ] Consider a more maintainable authentication arrangement.

Never store token values in repository documentation.

### Reduce unnecessary Live workflow executions

**Status: Phase 1 implemented and production-dispatch verified
23 December 2026.**

The former external five-minute scheduler still runs, but it now
dispatches the lightweight `live-dispatch.yml` workflow.

The dispatcher reads `match_registry.json` and
`live_dispatch_schedule.json`. It starts the heavy `live.yml`
workflow only when an event window is active.

Implemented Floorball window:

- Start: 15 minutes before scheduled match start.
- End: three hours after scheduled match start.
- Excludes completed, cancelled and postponed matches.
- Supports multiple simultaneous matches.

Golf windows are represented in `live_dispatch_schedule.json` but
are currently disabled until a future golf event is configured.

Verified:

- 122 Floorball regression tests passed.
- A no-event dispatcher run completed without starting Live.
- A controlled dispatcher run successfully started Live using the
  workflow token.
- The external cron-job.org dispatch was updated successfully.
  Its first production dispatch returned HTTP 204 and the
  corresponding dispatcher run skipped Live when no event was active.

Remaining:

- [ ] Add Daily source reconciliation for unresolved Floorball
      outcomes, including delayed WO registration.
- [ ] Define whether a delayed final WO outcome should notify.
- [ ] Configure and verify Golf event windows before re-enabling
      Golf Live monitoring.
- [ ] Review measured resource reduction after a representative
      period of normal use.

The lightweight dispatcher still runs every five minutes. It does
not install dependencies, Chromium or access sport sources, ntfy,
state or Git persistence when no event window is active.

### Workflow consolidation

**Status: Completed 23 December 2026.**

Retained:

- `daily.yml`: production Daily workflow.
- `live.yml`: production Live workflow.
- `test-regression.yml`: permanent consolidated regression suite.
- `floorball-daily-discovery.yml`: read-only real-data Discovery diagnostic.

Removed:

- Historical baseline tooling.
- The standalone iBIS v2 diagnostic.
- Individual Floorball test-wrapper workflows now covered by
  `test-regression.yml`.

Verification:

- `Test Event Platform Regression` run #14 succeeded on
  23 December 2026 after the removal.
- Both the general regression step and Floorball regression step
  passed.

The retained regression workflow continues to discover
`tests/test_floorball_*.py`.

### Modules and configuration

- [ ] Identify production and test imports.
- [ ] Review unused modules before deletion.
- [ ] Review obsolete manually configured Floorball Watches after
      operational acceptance.
- [ ] Preserve historical state.
- [ ] Verify Daily and Live after cleanup.

### Release

**Status: No release published after v1.2.0.**

Before a new release:

- [ ] Complete or explicitly assess operational acceptance.
- [ ] Assess unresolved notification incidents.
- [ ] Agree release scope.
- [ ] Run relevant regression tests.
- [ ] Update documentation.
- [ ] Obtain explicit approval.
- [ ] Publish the agreed release.

Do not infer a release solely from deployed code.

## 5. P2 – Presentation and connector opportunities

### Floorball presentation

Implemented highlighting covers goals, assists and penalties.

- [ ] Improve match-start wording.
- [ ] Evaluate additional event types.
- [ ] Introduce configurable notification preferences.

### GolfBox

- [ ] Evaluate richer individual-hole notifications using hole
      scores, strokes, score classes, totals and position.

### SGF Ranking

- [ ] Show previous and new values for ranking position, points
      and competition count.

### Tournytt

- [ ] Improve presentation of position, score, to-par, played
      holes and competition class.

### Min Golf

- [ ] Investigate availability of entry lists, start lists and
      upcoming competitions before implementation.

### Future capabilities

No implementation commitment has been made.

- [ ] Document reusable source-identification, configuration,
      normalization, baseline and notification guidance for new
      connectors.
- [ ] Create a reusable connector template.
- [ ] Evaluate multi-user subscriptions and preferences.
- [ ] Evaluate additional teams and competitions.
- [ ] Evaluate additional external event sources.
- [ ] Evaluate REST, web or mobile interfaces.
- [ ] Evaluate alternative notification providers.
- [ ] Improve operational monitoring and diagnostics.

## 6. Documentation and Project-source maintenance

### Documentation reconciliation

**Status: Completed, 22 December 2026.**

- [x] Restore PROJECT_CONTEXT.md as a complete handover.
- [x] Reconcile README.md with current operational status.
- [x] Reconcile docs/ARCHITECTURE.md with implemented architecture
      and verified limitations.
- [x] Review docs/decisions.md; no new decision was required.
- [x] Review docs/ways-of-working.md; no change was required.
- [x] Mark historical design documents as historical records.
- [ ] Reconcile historical design detail only if it is later found
      to contradict current implementation.

### ChatGPT Project-source maintenance limitation

**Status: Open process limitation.**

The permanent Sources view cannot currently be reliably replaced or
updated from this Work interface.

Until a supported update path is available:

- GitHub remains the sole authoritative source.
- At the start of a development session, attach or paste the current
  GitHub PROJECT_CONTEXT.md.
- Treat that supplied file as authoritative over any older Project
  source.
- Request other repository documents incrementally as required.

Do not claim that Project Sources were refreshed unless their current
contents have been directly confirmed.

## 7. Historical records retained for context

### iBIS v2 recovery

The November authentication recovery is implemented.

The shared v2 client, connector and Discovery integration were
verified with real data. The consolidated suite reached 112
passing Floorball tests, and golf regression checks passed.

This recovery resolved the old authentication blocker. It did not
establish end-to-end notification visibility.

### Earlier successful match validation

- 15 and 17 October: manual monitoring verified acquisition,
  goals, assists, penalties, period events, final results,
  notifications and state persistence.
- 23 October, MatchID 1750707: automatic monitoring worked;
  Lukas-specific assist highlighting was observed and registry
  completion was confirmed.
- 28 October, MatchID 1703581: successful monitoring was reported
  and registry completion was confirmed.
- 30 October, MatchID 1750712: registry completion was confirmed.

### Administrative outage closure

MatchID 1750719 was missed during the November authentication
outage.

With explicit approval, only monitoring_status was changed from
scheduled to completed.

No final snapshot was added and no historical notification was
sent.

This is an administrative exception, not successful monitoring or
a general recovery design.
