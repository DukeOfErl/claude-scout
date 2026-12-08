# Proposal

## Why

Scout's traction gate is only as good as its sources, and a source fails without any sign. AINews's old
feed kept answering HTTP 200 for three months after it froze on 2026-09-09, and nothing told the user.
Fetching is also done by the model through WebFetch. That needs a permission grant per domain, and it
costs tokens on every refresh for work that is entirely predictable. Work package 3 of
`docs/plugin-release-brief.md`.

## What Changes

- A **source check**: a standard-library Python script that tests each source. It checks that the source
  is reachable, parseable, dated and fresh for its cadence, measures its window depth and whether an
  archive is configured, and checks the discovery sources together (at least two, and their measured
  overlap). The verdict is pass, warn or fail per source and overall. It runs at onboarding, whenever
  the source list changes, and daily.
- **Failures reach the user** clearly and concisely: one yellow line per failing source (at most
  three) when the check runs in a session, and at the next session start for the daily check. Warnings
  go to `/scout:status` only.
- A **feed-fetching hook** fetches the sources once a day, asynchronously at session start, into a
  local cache of normalised entries. The refresh reads the cache, so the routine fetch needs no WebFetch
  grant. It fetches only from the default sources' hosts and from hosts the user lists in a plugin
  setting, never from private network addresses.
- Two **plugin settings**: feed fetching on or off (default on, stated in the README), and extra feed
  hosts (empty by default). With fetching off, hooks make no network requests and the refresh fetches
  through WebFetch as before.

## Capabilities

### New Capabilities

- `source-check`: what is checked per source and across discovery sources, the verdicts, and how
  failures are reported.
- `feed-fetch`: background fetching of sources into a local cache, its limits, and how the refresh
  uses it.

### Modified Capabilities

- `user-settings` (introduced by `plugin-packaging`): adds the feed-fetching switch and the extra-hosts
  list. This is an ADDED delta only, so it archives cleanly once `plugin-packaging` is archived.

## Impact

- New: `plugins/scout/hooks/fetch_feeds.py` (SessionStart, async), `plugins/scout/scout_check/`
  (the source check, runnable standalone), a `PostToolUse` branch that runs the check when
  `profile.json`'s sources change, and recorded feed fixtures under `tests/fixtures/feeds/`.
- The refresh policy reads cached entries first and falls back to WebFetch when fetching is off or the
  cache is stale. The refresh skill's WebFetch grants stay as the fallback.
- The cache and check results live in the plugin data directory, are never committed, and go on
  uninstall.
- README: what is fetched, from where, how often, and how to turn it off. CHANGELOG.
- Lands after `plugin-packaging`. `gap-backfill` builds on its window depth.
