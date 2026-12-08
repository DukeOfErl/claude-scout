# Design

## Context

Builds on `source-check`: hardened fetcher, host allowlist, normalised cache, window depth stored in the
check result, and async `fetch_feeds.py`. Probed on 2026-12-08 with curl:

- `https://tldr.tech/ai/2026-10-01` answers 200 with that day's issue (87 KB HTML).
  `https://tldr.tech/ai/2026-10-04` (a Sunday) answers 200 with no issue content, so "no issue" has to
  be recognised from the page, not from the status.
- `https://latent.space/api/v1/archive?sort=new&offset=0&limit=12` answers JSON with titles and dates.
  It is Substack's undocumented endpoint. `https://latent.space/archive` is the HTML equivalent.
- GenAI PM: no dated history (brief; see source-check Context).

## Goals / Non-Goals

**Goals:** continuous sightings across absences up to 60 days. Honest reporting beyond that.

**Non-Goals:** backfilling more than 60 days. Re-running promotion reviews "as of" past dates, since
reviews use today's evidence. Archives for user-added sources beyond the two shipped parsers.

## Decisions

### D1. The archive declaration lives in `profile.json`, the parsers in the plugin
`archive: {kind, url, parser}`. `url` takes `{date}` (ISO) or `{offset}`. `parser` names a parser
shipped in the plugin: `tldr-issue` or `substack-archive`. The declaration is data the model may
write, which is why the URL's host must pass the same allowlist as feeds (source-check D4). A
model-written archive therefore cannot reach a new host. The alternative, hard-coding archives per
default source, was rejected because users who swap sources could not add one.

### D2. Gap per source, from the source's own last successful fetch
The basis is the cache's newest successful `fetched_at` per source, not `state.json.last_checked`. The
fetch hook can run without a refresh following it, and a refresh can fail while the fetch succeeded. A
per-source gap is what the window depth is compared against.

### D3. Backfill order and limits
The uncovered span is the days from the last fetch to the oldest entry in today's feed. Days are
fetched newest first, so a limit cuts off the oldest, least valuable days. Limits: 60 days back, 60
requests a day, 1 request per second per host, and the fetch hook's existing caps. A paged listing
pages back until its entries are older than the span's start or the limit is hit. Backfilled entries go
to `cache/<source>/backfill-<YYYY-MM-DD>.json` with each entry's own date. The async hook's runtime
grows by up to about a minute after a long absence, which is acceptable because session start does
not wait.

### D4. Sighting dates
The policy's sighting rule becomes: sightings are dated by the entry's publication date when the
source gives one, else by the fetch date. Backfilled sightings carry `backfill: true`. This is
consistent with today's behaviour for daily runs, where entry date and fetch date are within a day.

### D5. Uncovered report
Each uncovered span is recorded as `{source, from, to, reason}` in the hook record and shown once at
the next session start (yellow, at most three lines), then kept in `/scout:status` for 30 days.

### D6. Migration
The defaults gain `archive` entries in the shipped default profile. For an existing profile, the next
foreground command offers to add the default archives to sources whose URL matches a default. It shows
the diff first and writes only on yes. The maintainer's `ainews` source keeps its name: sightings key on
it (profile note, 57 records).

## Risks / Trade-offs

- [The Substack endpoint changes] → the source check's archive probe warns (spec), and backfill falls back
  to "not covered" with that reason.
- [A TLDR "no issue" page changes shape and gets parsed as zero entries every day] → weekday pages with
  zero entries more than twice in a span are reported as parser failure, not as no issue.
- [Backfill makes old emerging items pass the gate in one run] → that is correct: they were seen in two
  channels on those dates. Promotion still needs traction evidence and the review, both dated today.

## Open Questions

- Whether `paged-listing` needs a per-source page size setting. 12 works for Latent Space, and nothing
  else uses it yet.
