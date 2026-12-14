# Tasks

Branch: `feat/gap-backfill` off `main` after `source-check` is merged. Archive after `source-check`.

## 1. Fixtures

- [ ] 1.1 Record or synthesise fixtures, marked synthetic or recorded with no personal data:
  - a TLDR weekday issue;
  - a TLDR 307 day;
  - a TLDR 200 page whose date mismatches the request;
  - two Latent Space archive JSON pages and three post pages;
  - an archive that answers 404;
  - a feed with a 14-day window.

  Verify: all load offline.

## 2. Parsers and gap detection

- [ ] 2.1 Write tests:
  - `tldr-issue`: dated entries on a weekday; none on 307; none on a date mismatch; no redirect ever followed (assert on the fake fetcher's calls);
  - `substack-archive`: dated entries, stopping at the span start;
  - gap computed from the per-source last fetch;
  - a 3-day gap → nothing;
  - a 40-day gap with a 14-day window → span 40..14;
  - a snapshot source → no span;
  - no archives → unchanged behaviour.

  Verify: the tests fail against stubs.
- [ ] 2.2 Implement the parsers and gap detection in the shared package. Verify: 2.1 passes.

## 3. Backfill in the fetch hook

- [ ] 3.1 Write tests:
  - newest-first order;
  - the 60-request cap, counting post fetches, with the rest reported;
  - the 60-day cap;
  - 1 request per second per host (fake clock);
  - archive host not approved → refused and reported;
  - backfill cache entries carry publication dates;
  - spans recorded once.

  Verify: the tests fail against a stub.
- [ ] 3.2 Implement backfill in `fetch_feeds.py` (D2, D3, D5). Verify: 3.1 passes, and a timed fixture run for a 40-day gap finishes within the async budget.
- [ ] 3.3 Seed faults into a **copy** with the `fault-seeding` skill: oldest-first order, follow redirects for dated pages, date live entries by publication date, compute the gap from `last_checked`. Verify: each is caught by a named test.

## 4. Archive verification, reporting, dating

- [ ] 4.1 Extend the source check with the archive probe (warn, not fail) and the session-start renderer with the uncovered line in the spec's exact form. Tests cover the spec scenarios. Verify: the tests pass.
- [ ] 4.2 Policy: backfilled entries become sightings dated by publication date with `backfill: true`, and live ones stay on fetch date. Extend the run-tldr line builder with the backfill clause, with tests. Verify: `/scout:refresh` under `--plugin-dir`, on scratch state with a fixture backfill, records sightings with the fixture's dates and live sightings with today's.
- [ ] 4.3 Both directions of the dating rule: replay a copy of the maintainer's state through the gate twice, with and without backfilled publication dates, on a synthetic 40-day absence. Verify: the PR lists every item that newly passes and every item that stops passing, each checked by hand. Any wrong pass blocks the merge.

## 5. Migration and docs

- [ ] 5.1 Add the default archives to the shipped profile, and the offer-with-diff for existing profiles (D6). Verify: on a copy of a real profile, the diff shows only added `archive` objects and no renamed source.
- [ ] 5.2 README: absences, what is backfilled and what is not, the 60-day limit. ADR 0090 (option A, per-source archives, backfill-only publication dating). CHANGELOG. Verify: `claude plugin validate --strict` passes.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after `source-check`.
