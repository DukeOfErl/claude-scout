# Tasks

Branch: `feat/gap-backfill` off `main` after `source-check` is merged. Archive after `source-check`.

## 1. Fixtures

- [ ] 1.1 Record fixtures: a TLDR weekday issue, a TLDR weekend non-issue page, two Latent Space archive JSON pages, an archive 404, and a feed whose window is 14 days. Verify: the fixtures load offline, and the weekend page is recognised as "no issue" by a scratch parse.

## 2. Parsers and gap detection

- [ ] 2.1 Write tests: `tldr-issue` yields dated entries for a weekday and none for a weekend; `substack-archive` yields dated entries and stops at the span start; gap from the per-source last successful fetch; 3-day gap → nothing; 40-day gap with 14-day window → span 40..14; profile without archives → unchanged behaviour. Verify: the tests fail against stubs.
- [ ] 2.2 Implement both parsers and gap detection in the shared package. Verify: 2.1 passes.

## 3. Backfill in the fetch hook

- [ ] 3.1 Write tests: newest-first order, 60-request cap with the remainder reported, 60-day cap, 1 request per second per host (fake clock), archive host not approved → refused and reported, backfill cache files carry entry dates, uncovered spans recorded once. Verify: the tests fail against a stub.
- [ ] 3.2 Implement backfill in `fetch_feeds.py` (D2, D3, D5). Verify: 3.1 passes, and a timed run against fixtures for a 40-day gap ends within the async budget.
- [ ] 3.3 Seed faults into a **copy** with the `fault-seeding` skill: oldest-first order, use the fetch date for backfilled entries, compute the gap from `last_checked`. Verify: each is caught by a named test.

## 4. Archive verification and reporting

- [ ] 4.1 Extend the source check with the archive probe (warn, not fail) and SessionStart with the uncovered-span lines. Tests cover the spec's scenarios with the exact wording. Verify: the tests pass.
- [ ] 4.2 Policy: sightings are dated by publication date (D4) and marked `backfill`; the refresh processes backfill cache files; the TL;DR mentions backfilled days (extend the run-tldr line builder and its tests). Verify: `/scout:refresh` under `--plugin-dir` on a scratch state with a fixture backfill records sightings with the fixture's dates.

## 5. Migration and docs

- [ ] 5.1 Add the default archives to the shipped default profile, and the offer-with-diff for existing profiles (D6). Verify: on a copy of the maintainer's `profile.json`, the diff shows only two added `archive` objects and no renamed source.
- [ ] 5.2 README: absences, what is backfilled, what is not (GenAI PM), the 60-day limit. ADR 0080: option A and per-source archives. CHANGELOG. Verify: `claude plugin validate --strict` passes.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after `source-check`.
