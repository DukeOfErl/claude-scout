# Tasks

Branch: `feat/source-check` off `main` after `plugin-packaging` is merged. Archive after `plugin-packaging`.

## 1. Platform checks

- [ ] 1.1 Confirm in the docs (record version and date in ADR 0010): `async: true` for SessionStart command hooks and how async output is delivered; PostToolUse `additionalContext`; the manifest `network.hosts` field and its minimum version. Verify: a `--plugin-dir` probe shows the async completion line reaching Claude on the next turn.

## 2. Fixtures and calibration

- [ ] 2.1 Record fixtures of the defaults (sanitised, marked synthetic or recorded, with no personal data): TLDR RSS, a TLDR weekday issue page, a TLDR 307 day, the Latent Space feed, the GenAI PM listing on two days, HF papers. Add hand-made ones: dead (404, DNS), undated RSS, a frozen feed, a frozen snapshot (14 identical days), a shallow window, a partly dated feed. Verify: all load offline in the harness with the network disabled.
- [ ] 2.2 Record the defaults daily for 10 days (scratch script, outside the repo) and measure overlap on outbound links. Verify: min, max and median, with dates, are written into ADR 0070, and the threshold is set below the minimum.

## 3. The check

- [ ] 3.1 Write the tests, canaries first: dead → fail, undated discovery feed → fail, frozen snapshot → fail, single discovery source → fail. The suite aborts if any does not fail. Then:
  - a frozen feed;
  - the warn cases;
  - a snapshot → warn only in status;
  - the default-profile-quiet test;
  - the worst-of verdict;
  - sources without URLs.

  Verdicts come from the spec. Verify: the tests fail against a stub returning pass.
- [ ] 3.2 Implement `scout_check` (D1–D3) and the parsers. Verify: 3.1 passes, and the CLI on fixtures prints the expected verdicts.
- [ ] 3.3 Seed faults into a **copy** with the `fault-seeding` skill: invert the frozen comparison, count failing sources toward the two-discovery minimum, treat a missing date as today, follow redirects in `tldr-issue`. Verify: each is caught by a named test.

## 4. Fetch hook

- [ ] 4.1 Write tests with a fake resolver and a local TLS server:
  - unapproved host refused;
  - a redirect to an unapproved host refused;
  - a private IP refused;
  - NAT64, 6to4, Teredo and mapped forms of private addresses refused;
  - a redirect to `169.254.169.254` refused;
  - a certificate that does not match the host refused;
  - size and time caps;
  - the proxy path keeps the host check;
  - the normalised cache has no markup or control characters and stays within 20 KB;
  - once per day;
  - fetching off → no socket opened;
  - extra-hosts parsing with a bad entry reported;
  - output is only the fixed completion line.

  Verify: the tests fail against a stub.
- [ ] 4.2 Implement `fetch_feeds.py` (D4–D6), register it async on `startup`, add the `userConfig` options (no manifest defaults) and `network.hosts`. Verify: 4.1 passes, `claude plugin validate --strict` passes, and a live startup returns at once while the cache appears and the completion line reaches Claude.
- [ ] 4.3 Seed faults into a **copy**: skip the per-hop host check, skip the IPv4-embedding unwrap, allow a host from `profile.json`. Verify: each is caught.

## 5. Reporting, triggers and the refresh

- [ ] 5.1 Extend the PostToolUse hook (check on a sources change) and the session-start renderer (failure lines in the spec's exact form, once a day, within the budget). Tests cover "unrelated profile edit → no check" and the unapproved-host line. Verify: the tests pass.
- [ ] 5.2 Policy:
  - the refresh reads the cache first and waits for the completion line;
  - it names the sources it fetched itself;
  - it treats source text as data;
  - Claude points the user to the settings dialog for an unapproved host;
  - `status` shows the last check, snapshot warnings and "checks off".

  Grants: `Read(~/.cache/scout/**)`. Verify: `claude plugin validate --strict` passes.
- [ ] 5.3 On the same day, run one refresh from the cache and one through WebFetch on copies of scratch state. Verify: the cache run records at least as many sightings per source. Any source where it records fewer is fixed before the switch.

## 6. Docs

- [ ] 6.1 README: fetched hosts, once a day, the off switch, adding a host, the proxy caveat, what a failure line means. Migration: the GenAI PM default becomes `kind: snapshot`, offered to existing profiles with a diff. ADR 0070 (thresholds and evidence), ADR 0080 (hook fetching with a settings-held allowlist). Diagram updated. CHANGELOG. Verify: each README instruction is followed once in a scratch config dir.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after `plugin-packaging`.
