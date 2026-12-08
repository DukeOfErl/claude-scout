# Proposal

## Why

A refresh runs in the background, and the user hears about it only if the model chooses to report it.
Today a run that found nothing and a run that never happened look the same to the user. The brief
decides that every refresh ends with one plain line, and that "nothing changed" is said, never left
as silence. Work package 2 of `docs/plugin-release-brief.md`; release 0.2.0 needs it.

## What Changes

- At the end of every refresh, the user sees **one TL;DR line** in the session where the refresh ran.
  It names what changed in the digest: new items, promotions, demotions, rejections, re-reviews. When
  nothing changed, it says **"No changes"**.
- The same line is shown **once more at the next session start**, in dim cyan. That keeps it apart from
  the yellow warnings, so a run finished in a session the user has since closed is still seen.
- A refresh that ends **without recording a run** is reported as such instead of passing in silence.
- The line is computed by a hook, from a comparison of item statuses before and after the run, not
  written by the model. So it cannot claim a change that did not happen, and "No changes" is reliable.

## Capabilities

### New Capabilities

- `run-summary`: the one-line result of a refresh, how it is computed, where and how often the user
  sees it.

### Modified Capabilities

None. `session-start-notice` (from `plugin-packaging`) gains a caller but no changed requirement: the
replay is specified in `run-summary`.

## Impact

- New hook script `plugins/scout/hooks/announce_run.py` on `Stop` and `SubagentStop`. The
  SessionStart hook gains the replay. The hook-owned record gains a status snapshot and a
  "last replayed" marker.
- `state.json.run_log` entries gain a `tldr` field written by the hook path, so `/scout:status` can show
  recent TL;DRs. No other state format change.
- Depends on `plugin-packaging` (hook package, hook record, SessionStart hook). Lands after it.
- README: one sentence on what the user sees after a refresh. CHANGELOG entry.
