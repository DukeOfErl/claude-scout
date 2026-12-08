# Proposal

## Why

Scout keeps working only while the user keeps opening sessions. Each feed holds a limited window:
measured on 2026-11-10 and again on 2026-12-08, about 4 weeks for TLDR AI and 2 weeks for AINews. A
longer absence silently loses every sighting in between. That also skews the traction gate, whose
"≥2 channels ≥14 days apart" arithmetic depends on dated sightings. The brief chose option A: backfill
from each source's dated archive, and say plainly when a gap is longer than any archive can cover.
Work package 4 of `docs/plugin-release-brief.md`.

## What Changes

- Each source in `profile.json` may declare an optional **`archive`**: dated pages (a URL template with a
  date) or a paged listing (a URL template with an offset). The defaults are configured for TLDR AI
  (dated pages) and AINews (Latent Space's paged archive). GenAI PM has no dated history and gets none.
- After an absence, the daily fetch **detects the gap** for each source, as days since its last
  successful fetch compared with its window depth from the source check. Where the gap exceeds the
  window and an archive exists, it **backfills** the missing span into the cache, within fixed request
  limits.
- Backfilled entries become sightings **dated by their publication date** and marked as backfilled, so
  the gate's day arithmetic stays correct.
- When a gap is longer than a source's window and it has no working archive, or longer than the
  backfill limit, the user is told once: which sources, which dates may be missing.
- The source check also verifies each configured archive (reachable, parseable, dated).

## Capabilities

### New Capabilities

- `gap-backfill`: gap detection, archive-based backfill, the dating of backfilled sightings, and the
  report of what could not be covered.

### Modified Capabilities

- `source-check` (introduced by `source-check`): adds archive verification. This is an ADDED delta, so
  it archives after `source-check`.

## Impact

- `profile.json.sources[].archive` is a new optional field. Existing profiles without it keep working.
  The defaults are added to the maintainer's profile in a one-time migration, shown to the user before
  it is written.
- `fetch_feeds.py` gains backfill. Archive parsers: `dated-pages` HTML for TLDR, `substack-archive` JSON
  for Latent Space. The Substack endpoint is undocumented: the source check catches it if it changes.
- Policy: the refresh treats backfilled entries as dated sightings, and the TL;DR mentions a backfill.
- Depends on `source-check` (window depth, fetcher, host rules). Not needed for 0.2.0.
