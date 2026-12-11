# Design

## Context

Builds on `plugin-packaging`:
- the single sequential `on_stop.py` on `Stop`/`SubagentStop` (D4), because hooks on one event run in
  parallel;
- the hook record (D6);
- the session-start renderer with grammar and budget (D7).

The refresh runs in the `scout:refresher` fork. `SubagentStop` input carries `agent_type` (verified in
the docs; plugin-packaging task 1.4 confirms it live). Item statuses: `new`, `watching`, `shortlisted`,
`suggested`, `adopted`, `declined`, `snoozed`, `demoted` and `rejected`.

## Goals / Non-Goals

**Goals:** a TL;DR the model cannot get wrong, in one line, seen even after the session closes, without
any hook writing scout state.

**Non-Goals:** source health (`source-check`) and backfill reporting (`gap-backfill`), which add their
own clauses later. Rewording the model's `run_log.summary`.

## Decisions

### D0. Where the line can be shown (observed 2026-12-11, ADR 0010)

A `systemMessage` from a `SubagentStop` hook is not shown to the user, so the forked refresh's own stop
cannot announce anything. When the background agent finishes, Claude relays its result in a main-thread
turn, and that turn ends with a `Stop`. The announce step therefore runs on `SubagentStop` only to take
the snapshot and compute the line, which it stores as `pending_live`. The next main-thread `Stop` shows
it. The same applies to D3's warning. This keeps the spec's "in the session where the refresh ran, when
it finishes", give or take the relay turn.

### D1. An announce step inside `on_stop.py`, before the commit
It runs under the same `flock`, so the commit and the announcement see the same state. It is not a
separate hook entry: the platform would run that in parallel with the commit.

### D2. Snapshot in the hook record
`snapshot = {run_count, items: {id: [status, review_hash]}, sightings}`, where `review_hash` hashes
`scores` and `negative_signals`. If `len(run_log)` equals `run_count`, return at once (the common path).
If it is larger, diff against the snapshot:

| Category | Rule |
|---|---|
| new | id not in the snapshot |
| promoted | moved into `shortlisted` |
| demoted/rejected | moved into `demoted` or `rejected` |
| re-reviewed | `review_hash` changed with no status change |

User-reaction transitions (`suggested`, `adopted`, `declined`, `snoozed`) are excluded. The announce
step then builds the line from display names passed through `strip_controls()`, appends it to the
record's `tldrs` (keeping the last three), sets `pending_replay`, and saves the snapshot.

If `state.json` does not parse, it skips. The commit hook and the session-start warning already cover
that state.

### D3. "Ended without a run"
On `SubagentStop` with `agent_type == "scout:refresher"`, if `run_log` did not grow, show the warning.
Other agents, including internal ones with an empty `agent_type`, are ignored.

### D4. Rendering
TL;DR in cyan (`36`, not dim: the UX review found dim cyan nearly invisible on light themes). Warnings
in yellow. Live lines go out through `systemMessage` at that turn end. Replays go through the
session-start renderer at the lowest rank, so a busy morning may push the replay into "N more", which is
acceptable.

## Risks / Trade-offs

- **Two sessions see the new run.** The `flock` makes the first announce, and the second sees
  `run_count` equal. The live line appears in the session whose stop event fired first, normally the
  one that ran the refresh.
- **Uninstall deletes the TL;DR history.** Accepted: `run_log.summary` in `state.json` remains the
  durable record.
- **A main-thread refresh**, if the fork fell back to the main thread, gets its line on `Stop`, but the
  no-run warning needs the agent type, so it is skipped there. The README says so.
