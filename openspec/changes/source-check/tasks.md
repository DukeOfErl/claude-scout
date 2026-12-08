# Tasks

Branch: `feat/source-check` off `main` after `plugin-packaging` is merged. Archive after
`plugin-packaging`, because this change's `user-settings` delta needs that capability to exist.

## 1. Decide what the spec depends on

- [ ] 1.1 Apply the maintainer's D2 decision on undated GenAI PM entries (measured 2026-12-08: undated). Update the source-check spec (and the default sources, for option a) before any code. Verify: `openspec validate source-check --strict` passes, and the spec's fail rule matches the decision.
- [ ] 1.2 Confirm from the hooks docs (version recorded) that `async: true` exists for SessionStart command hooks, that `PostToolUse` can return `additionalContext`, and what the time limits are. Verify: a probe under `--plugin-dir`. Record the result in ADR 0010.

## 2. Fixtures and calibration

- [ ] 2.1 Record fixtures for the three defaults plus HF papers (sanitised, no cookies), and hand-made fixtures: dead (404 and DNS failure), undated RSS, frozen feed (newest 90 days, daily cadence), shallow window (4 days), partly dated. Verify: the fixtures load in the test harness offline, with the network disabled.
- [ ] 2.2 Record the defaults daily for 10 days (a scratch script, outside the repo), and compute overlap per day. Verify: the observed min, max and median are written into ADR 0060 with dates, and the overlap threshold is set below the minimum.

## 3. The check

- [ ] 3.1 Write tests canaries first: dead → fail, undated discovery → fail, single discovery source → fail. The suite aborts if any of them yields anything else. Then frozen → fail, the warn cases, pass cases, worst-of overall verdict, sources without URL → not checked. Expected verdicts come from the spec. Verify: the tests fail against a stub that returns pass.
- [ ] 3.2 Implement `scout_check` (parsers, per-source checks, cross-source overlap, result file, CLI). Verify: 3.1 passes, and `python3 -m scout_check --fixtures tests/fixtures/feeds --json` prints the expected verdicts.
- [ ] 3.3 Seed faults into a **copy** with the `fault-seeding` skill: invert the frozen comparison, count failing sources toward the two-discovery minimum, treat a missing date as today. Verify: each is caught by a named test.

## 4. Fetch hook

- [ ] 4.1 Write tests with a local fake resolver and fetcher: unapproved host refused, private IP refused, redirect to `169.254.169.254` refused, size and time caps enforced, normalised cache written without markup, once per day, fetching off → no fetcher call at all, extra-hosts parsing with a bad entry reported. Verify: the tests fail against a stub.
- [ ] 4.2 Implement `hooks/fetch_feeds.py` (D4, D5, D6). Register it async on SessionStart, and add the `userConfig` options `fetch_feeds` and `extra_feed_hosts`. Verify: 4.1 passes, `claude plugin validate --strict` passes, and a live session start returns at once while the cache appears within a minute.
- [ ] 4.3 Seed faults into a **copy**: skip the redirect re-check, and allow a host from `profile.json` directly. Verify: both are caught.

## 5. Reporting and triggers

- [ ] 5.1 Extend the `PostToolUse` hook: on a sources change in `profile.json`, run the check synchronously and return the result. Extend SessionStart: yellow fail lines (at most 3, `+N more`), once per day per source. Tests cover both, plus "unrelated profile edit → no check". Verify: tests pass, and the exact line from the spec scenario is asserted.
- [ ] 5.2 Policy: the refresh reads the cache first and names the sources it fetched itself; `status` shows the last check (all verdicts, warnings, overlap, "checks off" when fetching is off). Verify: a live `/scout:refresh` with a fresh cache makes no WebFetch call for the sources (debug log).

## 6. Docs

- [ ] 6.1 README: what is fetched, which hosts, once a day, the off switch, adding a host in `/config`, what a fail line means and what to do. ADR 0060: the check's thresholds and their evidence. ADR 0070: hook fetching with a host allowlist held in settings. Diagram: add the daily fetch and check to the session timeline. CHANGELOG. Verify: each README instruction is followed once in a scratch config dir.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after `plugin-packaging`.
