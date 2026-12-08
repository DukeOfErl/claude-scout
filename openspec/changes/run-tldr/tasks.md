# Tasks

Branch: `feat/run-tldr` off `main` after `plugin-packaging` is merged.

## 1. Platform check

- [ ] 1.1 Confirm from plugin-packaging's ADR 0010 (task 1.3) the `SubagentStop` stdin field that identifies the agent, and that `systemMessage` from a `SubagentStop` hook is shown to the user. If either is missing, probe with `--plugin-dir`. Verify: the result is recorded in ADR 0010 with version and date. If no agent identity exists, D3's warning is dropped from the spec before coding.

## 2. Line computation

- [ ] 2.1 Write tests first from the run-summary spec, using fixture before/after `state.json` pairs: two new and one promoted (exact line), seven new (`+4 more`), only sightings (`No changes (14 sightings recorded).`), first run, model summary claiming a false promotion, user-reaction transitions excluded, re-review detected. Expected strings come from the spec text, not from running the code. Verify: the tests fail against a stub.
- [ ] 2.2 Implement the diff and line builder in the shared hook package (D2). Verify: 2.1 passes.

## 3. Announce hook

- [ ] 3.1 Write tests: no new run → silent and fast; new run → `systemMessage` in dim cyan, `tldr` written to the newest `run_log` entry, snapshot updated, `pending_replay` set; unparseable `state.json` → line shown, no write-back; refresh agent stops with no new run → yellow warning; two concurrent invocations → one announcement. Verify: the tests fail against a stub.
- [ ] 3.2 Implement `hooks/announce_run.py` and wire it before `commit_state.py` on `Stop` and `SubagentStop`. Verify: 3.1 passes, and in the commit-hook test, the commit after a run includes the `tldr` field.
- [ ] 3.3 Seed faults into a **copy** with the `fault-seeding` skill: count `suggested` as a change, compare against the current state instead of the snapshot, skip the snapshot save. Verify: each mutant is caught by a named test.

## 4. Replay at session start

- [ ] 4.1 Extend the SessionStart hook tests: pending replay shown once with date, cleared after, two runs → `(1 earlier run: /scout:status)`, warnings ordered before the TL;DR, stripped-ANSI text readable. Then implement. Verify: the tests pass, and a second SessionStart invocation prints nothing for the same run.

## 5. Docs and live check

- [ ] 5.1 Policy: `status` shows the last three `run_log[].tldr`, and the refresh's own final message no longer composes a summary line for the user. README: what the user sees after a refresh. CHANGELOG: Added entry. ADR 0050: the hook computes the TL;DR and writes it back to `state.json` (the race accepted in D2). Verify: `claude plugin validate --strict` passes.
- [ ] 5.2 Live check under `--plugin-dir` with a scratch `CLAUDE_CONFIG_DIR`: run `/scout:refresh` twice, the second time with nothing new. Verify: the first shows a change line, the second shows `Scout refresh: No changes…`, and the next session start replays it once in dim cyan.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after merge.
