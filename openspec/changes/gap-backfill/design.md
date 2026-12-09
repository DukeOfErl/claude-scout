# Design

## Context

Builds on `source-check`: the hardened fetcher, the host allowlist, the cache in `~/.cache/scout/`,
window depth in the check result, `fetch_feeds.py`, and the `tldr-issue` parser, which never follows
redirects. Probed on 2026-12-08 and spot-checked on 2026-12-09:

- `tldr.tech/ai/2026-10-01` answers 200 with that day's issue. `tldr.tech/ai/2026-10-04` and
  `/2026-11-29` answer **307 → `/ai`**. Following the redirect would land on the latest issue, which is
  a plausible-looking wrong answer.
- `latent.space/api/v1/archive?sort=new&offset=0&limit=12` returns 12 dated posts as JSON, with titles
  only. Their content takes one request per post. The endpoint is Substack's and undocumented.
- GenAI PM is a `snapshot` source (source-check).

## Goals / Non-Goals

**Goals:** continuous sightings across absences up to 60 days, honest reporting beyond, no loosening of
the gate for live runs.

**Non-Goals:** more than 60 days; re-running promotion reviews "as of" past dates; archives for
user-added sources beyond the two shipped parsers.

## Decisions

### D1. Archive declaration in `profile.json`, parsers in the plugin
`archive: {kind, url, parser}`. The URL contains `{date}` or `{offset}`, and the parser is one of
`tldr-issue` or `substack-archive`. The URL's host passes the same allowlist as feeds, so a
model-written archive cannot reach a new host.

### D2. Gap per source from its own last successful fetch
The cache's newest successful `fetched_at` per source is used, not `state.json.last_checked`: a fetch can
succeed while a refresh fails, and the other way round.

### D3. Order and limits
- Days are fetched newest first, so a limit cuts the oldest.
- Limits: 60 days back, 60 requests a day (shared by listing pages and post fetches), 1 request a second
  per host, plus the fetcher's caps.
- A paged listing pages back until entries are older than the span, then fetches each post in the span
  within the budget.
- Results go to `~/.cache/scout/feeds/<source>/backfill-<date>.json` with entry dates.
- The async hook runs up to about a minute longer after a long absence, which is acceptable because
  startup does not wait.

### D4. Dating: backfill only
Only `backfill: true` entries take their publication date, and live sightings stay on fetch date. The
core-assumptions review showed that dating every sighting by publication date would let a first run pass
"≥2 channels ≥14 days apart" on day one, by setting a 4-week-old TLDR entry against a fetch-dated GenAI
PM sighting. That loosens the gate. Per the rule-change guidance, both directions are measured (task
4.3) before merge: what newly passes under backfill dating, and what no longer passes.

### D5. Uncovered report
Spans `{source, from, to, reason}` are stored in the hook record. They are rendered once through the
session-start budget and kept in `/scout:status` for 30 days.

### D6. Migration
The default profile gains `archive` on TLDR AI and AINews. For an existing profile, the next foreground
command offers to add archives to sources whose URL matches a default, shows the diff, and writes only on
a yes. Source names are kept, because sightings key on them.

## Risks / Trade-offs

- [The Substack endpoint changes] → the archive probe warns, and backfill reports "not covered" with
  that reason.
- [TLDR changes how it marks a day without an issue (for example 200 with the latest issue)] → the
  issue-date check on the page still rejects it. A fixture covers a 200 whose date mismatches.
- [Backfill lets old emerging items pass in one run] → correct when both sightings are real and dated.
  Promotion still needs today's traction evidence and review. Task 4.3 lists what moves.
