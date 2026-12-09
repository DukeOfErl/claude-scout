# Proposal

## Why

Scout keeps working only while the user keeps opening sessions. Each feed holds a limited window, about
4 weeks for TLDR AI and 2 weeks for AINews (measured 2026-11-10 and 2026-12-08). A longer absence
silently loses every sighting in between, which also skews the traction gate's "≥2 channels ≥14 days
apart" arithmetic. The brief chose option A: backfill from each source's dated archive, and say plainly
when a gap is longer than any archive can cover. Work package 4 of `docs/plugin-release-brief.md`.

## What Changes

- **Optional archive per source** in `profile.json`, of two kinds:
  - dated pages: a URL template with a date, for TLDR AI;
  - a paged listing: a URL template with an offset, for Latent Space's archive endpoint.

  Snapshot sources, such as GenAI PM, have none and need none.
- **Gap detection per source** after an absence: days since the source's last successful fetch,
  compared with its window depth from the source check. Spans beyond the window are backfilled from the
  archive into the cache, newest first, within fixed limits. A Latent Space post costs one request
  within that budget.
- **Dating**: backfilled entries become sightings dated by their **publication date** and marked as
  backfilled. Live sightings keep fetch dating, so the gate is not loosened for normal runs. A task
  replays the maintainer's state under both rules and lists what newly passes.
- **Days without an issue**: TLDR's dated pages answer 307 on days without an issue. They are not
  followed and count as "no issue".
- **Reporting**: spans that stay uncovered (no archive, a broken archive, or a limit hit) are reported
  once per source, within the session-start budget. Snapshot sources are never reported. The run's
  TL;DR mentions how many days were backfilled.
- **The source check probes each configured archive.** A broken archive warns.

## Capabilities

### New Capabilities

- `gap-backfill`: gap detection, archive-based backfill, the dating of backfilled sightings, and the
  report of what could not be covered.

### Modified Capabilities

- `source-check` (from `source-check`): adds archive verification. This is an ADDED delta, so it
  archives after `source-check`.

## Impact

- `profile.json.sources[].archive` is a new optional field. The defaults are added to existing profiles
  through an offer that shows the diff before writing.
- `fetch_feeds.py` gains backfill, with the `tldr-issue` parser (no redirects) and a `substack-archive`
  parser. The Substack endpoint is undocumented, so the source check watches it.
- Policy: backfilled entries are dated sightings marked `backfill: true`. The TL;DR builder adds the
  backfill clause.
- Depends on `source-check`. Not needed for 0.2.0.
