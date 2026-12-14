# Tasks

Branch: `feat/run-tldr` off `main` after `plugin-packaging` is merged.

## 1. Line computation

- [ ] 1.1 Write tests first, from the run-summary spec, on synthetic before/after `state.json` pairs. Cover:
  - two new and one promoted (exact line);
  - seven new (`+4 more`);
  - only sightings (`No changes (14 sightings recorded).`);
  - the baseline line;
  - a false model claim;
  - user-reaction transitions excluded;
  - a re-review detected;
  - display names with an escape sequence stripped.

  Expected strings come from the spec text. Verify: the tests fail against a stub.
- [ ] 1.2 Implement the diff and line builder in `scout_hooks` (D2). Verify: 1.1 passes.

## 2. Announce step

- [ ] 2.1 Write tests:
  - no new run → silent and fast;
  - new run → cyan `systemMessage`, `tldrs` kept at three, `pending_replay` set, snapshot saved, and **no state file modified** (compare mtimes and hashes);
  - unparsable `state.json` → skipped;
  - `scout:refresher` stops with no run → the exact warning;
  - another `agent_type` or an empty one → nothing;
  - two concurrent invocations → one announcement.

  Verify: the tests fail against a stub.
- [ ] 2.2 Implement the step in `on_stop.py` before the commit (D1). Verify: 2.1 passes, and the commit tests from plugin-packaging still pass unchanged.
- [ ] 2.3 Seed faults into a **copy** with the `fault-seeding` skill: count `suggested` as a change, diff against current state instead of the snapshot, skip the snapshot save, match `agent_type` by prefix only. Verify: each is caught by a named test.

## 3. Replay

- [ ] 3.1 Extend the session-start tests:
  - replay shown once with its date;
  - cleared afterwards;
  - two runs → `(1 earlier run: /scout:status)`;
  - five days old → dropped;
  - lowest rank inside the budget;
  - colour-stripped text readable.

  Then implement. Verify: the tests pass, and a second startup prints nothing for the same run.

## 4. Docs and live check

- [ ] 4.1 Policy: `status` shows the record's last three TL;DRs, and the refresh no longer composes a user-facing summary line. README: what appears after a refresh. CHANGELOG. ADR 0060: the hook computes the TL;DR and keeps it outside state. Verify: `claude plugin validate --strict` passes.
- [ ] 4.2 Live check under `--plugin-dir` with scratch `SCOUT_STATE_DIR`: run `/scout:refresh` twice, the second time with nothing new. Verify: the first run shows a change line, the second shows `Scout refresh: No changes…`, and the next startup replays it once in cyan.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after `plugin-packaging`.
