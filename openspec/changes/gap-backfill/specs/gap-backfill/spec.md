# Spec Delta

## Purpose

Keeps scout's sighting history continuous across absences longer than a feed's window, and tells the
user plainly which dates could not be recovered.

## ADDED Requirements

### Requirement: Optional archive per source
A source MAY declare an `archive` of kind `dated-pages` (a URL template containing a date) or
`paged-listing` (a URL template containing an offset), with a parser name. A source without `archive`
SHALL keep working as before.

#### Scenario: Profile without archives
- **WHEN** `profile.json` has no `archive` on any source
- **THEN** fetching and refreshing behave as without this change, and gaps are reported as not coverable

### Requirement: Gap detection per source
For each source, the gap SHALL be the number of days since its last successful fetch. A gap larger than
the source's window depth from its latest source check SHALL be treated as an uncovered span from the
last fetch to the oldest entry now in the feed.

#### Scenario: Away 40 days, feed window 14 days
- **WHEN** a source was last fetched 40 days ago and its window depth is 14 days
- **THEN** the span from 40 to 14 days ago is uncovered for that source

#### Scenario: Away 3 days
- **WHEN** the gap is smaller than the window depth
- **THEN** no backfill is attempted for that source

### Requirement: Backfill from the archive within limits
For an uncovered span on a source with an archive, the daily fetch SHALL fetch archive pages covering
it, back to at most 60 days. It SHALL make at most one request per second per host and at most 60 archive
requests per day. Archive hosts SHALL obey the same host and address rules as feeds.

#### Scenario: TLDR after 40 days
- **WHEN** TLDR AI has a 26-day uncovered span and a `dated-pages` archive
- **THEN** the dated pages for those days are fetched, and days without an issue add no entries and no error

#### Scenario: Request limit reached
- **WHEN** the uncovered spans need more than 60 requests
- **THEN** the most recent days are fetched first, and the rest is reported as not covered

### Requirement: Backfilled sightings keep their publication date
Entries from an archive SHALL become sightings dated by the entry's publication date and marked
`backfill: true`. One source SHALL still count at most one sighting per item per day.

#### Scenario: Gate arithmetic after a backfill
- **WHEN** an item was seen in AINews on a date recovered by backfill, 20 days before its TLDR sighting
- **THEN** the gate sees two channels 20 days apart

### Requirement: What could not be covered is reported once
When any span stays uncovered, because a source has no archive, its archive failed, or a limit was hit,
the user SHALL be told once, in one yellow line per source (at most three). Each line names the source and
the missing dates.

#### Scenario: GenAI PM after 40 days
- **WHEN** GenAI PM has no archive and was away 40 days
- **THEN** the next session start shows one line: GenAI PM has no dated archive, so entries from that span may be missed

### Requirement: The run summary mentions backfills
When a refresh processed backfilled entries, its TL;DR SHALL say how many days were recovered and from
which sources.

#### Scenario: Refresh after backfill
- **WHEN** a refresh processed 26 days recovered from TLDR AI
- **THEN** its TL;DR includes `backfilled 26 days (tldr-ai)`
