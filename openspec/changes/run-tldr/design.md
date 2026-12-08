# Design

## Context

Builds on `plugin-packaging`, whose shared hook package provides state paths, safe JSON loading and
an atomic hook record. Its SessionStart hook and its `Stop`/`SubagentStop` wiring also come from there.
The refresh runs forked (`context: fork`), so it ends with a `SubagentStop`. If the fork falls back to
the main thread, it ends with a `Stop`. `state.json.items[*].status` takes the values `new`,
`watching`, `shortlisted`, `suggested`, `adopted`, `declined`, `snoozed`, `demoted` and `rejected`
(policy). Every run appends to `state.json.run_log` as `{date, summary}`.

## Goals / Non-Goals

**Goals:** a TL;DR the model cannot get wrong; one line; seen even if the session that ran the refresh
is gone.

**Non-Goals:** reporting source health. That is `source-check`, whose failures have their own yellow
lines. Rewording the model's `run_log.summary`, which stays as the detailed record.

## Decisions

### D1. A separate hook script, `announce_run.py`, on `Stop` and `SubagentStop`
It runs before `commit_state.py` in `hooks.json`, so the commit includes the `tldr` it writes. The
alternatives were folding it into `commit_state.py`, or relying on the model to relay the line.
Folding was rejected because announcing must work without any git repo. Relaying was rejected because
it is the unreliable path the brief moved away from.

### D2. Snapshot in the hook record
The record keeps `snapshot = {run_count, items: {id: status}, sightings: <total>}`. On each invocation
the hook compares `len(run_log)` with `snapshot.run_count`. Equal means no new run: return at once,
which is the common path and cheap. Larger means a new run: compute the diff, build the line, write
`tldr` onto the newest `run_log` entry, save the new snapshot and record `pending_replay`.

Categories come from status transitions:
- `new`: an id not in the snapshot.
- `promoted`: a move into `shortlisted`.
- `demoted/rejected`: a move into `demoted` or `rejected`.
- `re-reviewed`: an item whose `negative_signals`/`scores` changed without a status change. This needs
  a per-item hash of those fields, kept in the snapshot.

User-reaction transitions (`suggested`, `adopted`, `declined`, `snoozed`) happen in `suggest`, not in a
refresh, and are excluded.

**Writing `tldr` into `state.json` from a hook** races with the model writing `state.json`. Mitigation:
read, modify and rename atomically, and only when the file parses. If it does not parse, skip the
write-back, still show the line, and leave `pending_replay`. This is the one place a hook writes model
state. The alternative was keeping the TL;DR only in the hook record, but `/scout:status` shows the
TL;DR history, and the record is deleted on uninstall.

### D3. Detecting "refresh ended without a run"
For `SubagentStop`, the hook reads the agent identity from stdin (field name verified in
plugin-packaging task 1.3). If it is scout's refresh agent and `run_log` did not grow, the hook emits
the yellow warning. A main-thread `Stop` cannot be told apart from an ordinary turn, so this warning is
only given for the forked path. That limit is stated in the README.

### D4. Rendering
TL;DR: `\033[2;36m` (dim cyan) … `\033[0m`, through `systemMessage`. Warnings keep `\033[33m`. The
same caveat as 0.1.0 applies: if a literal `[2;36m` ever shows, the codes are escaped and must come
out. The text carries meaning without the colour (spec).

### D5. Replay
The SessionStart hook shows `pending_replay` (date and line) once, then clears it. If more runs
happened, it adds the count. Ordering among SessionStart lines: warnings first, the TL;DR last.

## Risks / Trade-offs

- [Two sessions both see a new run] → the hook record's `flock` (from plugin-packaging D5) makes the
  first one announce. The second sees `run_count` equal and stays silent. The line therefore appears
  in the session where the subagent stopped, which is the one that ran it.
- [Model edits `state.json` between the hook's read and rename] → the rename overwrites that edit. The
  window is small because the hook runs at stop time, but it is real. The test suite covers the
  "unparseable → skip" path. The overwrite window is accepted and documented in the ADR.
- [First run after upgrading from 0.1.0 has no snapshot] → the "first run since install" line is
  wrong for an old user. The wording says "first run scout can compare from", which holds in both cases.
