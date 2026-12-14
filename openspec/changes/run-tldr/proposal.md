# Proposal

## Why

A refresh runs in the background, and the user hears about it only if the model chooses to report it. A
run that found nothing and a run that never happened look the same. The brief decides that every
refresh ends with one plain line, and that "nothing changed" is said rather than left as silence. Work
package 2 of `docs/plugin-release-brief.md`; release 0.2.0 needs it.

## What Changes

- At the end of every refresh, the user sees **one TL;DR line** in the session where it ran. It names
  what changed in the digest (new items, promotions, demotions and rejections, re-reviews) by display
  name. When nothing changed it says **"No changes"**.
- The same line is shown **once more at the next session start**, in cyan, within the session-start
  budget. That way a run finished in a session the user has since closed is still seen. Replays older
  than three days are dropped.
- A refresh agent that ends **without recording a run** is reported as a warning.
- The line is **computed by a hook** from item statuses before and after the run, not written by the
  model. It is kept in the hook record only: hooks never write scout state. `/scout:status` shows the
  last three.

## Capabilities

### New Capabilities

- `run-summary`: the one-line result of a refresh, how it is computed and kept, and where and how often
  the user sees it.

### Modified Capabilities

None. The replay obeys `session-start-notice`'s grammar and budget (from `plugin-packaging`) without
changing its requirements.

## Impact

- A new announce step in `on_stop.py`, which runs before the commit in the same sequential entry point.
  It is not a second hook, because hooks on one event run in parallel.
- The hook record gains a status snapshot, the last three TL;DRs and a pending replay. No state format
  change.
- Depends on `plugin-packaging` and lands after it. README sentence, CHANGELOG entry.
