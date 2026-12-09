# Spec Delta

## Purpose

Keeps scout's sighting history continuous across absences longer than a feed's window, and tells the
user plainly which dates could not be recovered.

## ADDED Requirements

### Requirement: Optional archive per source
A source of kind `feed` MAY declare an `archive`. Its kind is `dated-pages` (a URL template containing a
date) or `paged-listing` (a URL template containing an offset), and it names a parser. A source without
one SHALL keep working as before.

#### Scenario: Profile without archives
- **WHEN** no source declares an `archive`
- **THEN** fetching and refreshing are unchanged, and gaps beyond a feed's window are reported as not coverable

### Requirement: Gap detection per feed source
For each source of kind `feed`, the gap SHALL be the days since its last successful fetch. When the gap
is larger than the source's window depth, the span from the last fetch to the oldest entry now in the
feed SHALL be treated as uncovered. Snapshot sources SHALL be excluded.

#### Scenario: Away 40 days, feed window 14 days
- **WHEN** a feed was last fetched 40 days ago and its window depth is 14 days
- **THEN** the span from 40 to 14 days ago is uncovered for it

#### Scenario: Away 3 days
- **WHEN** the gap is smaller than the window depth
- **THEN** no backfill is attempted

#### Scenario: Snapshot source after an absence
- **WHEN** GenAI PM, a snapshot, was last fetched 40 days ago
- **THEN** no span is computed or reported for it

### Requirement: Backfill within limits
For an uncovered span on a source with an archive, the daily fetch SHALL fetch archive pages newest first,
back to at most 60 days. It SHALL make at most one request per second per host and at most 60 archive
requests per day, each subject to the same host and address rules as feeds.

#### Scenario: TLDR after 40 days
- **WHEN** TLDR AI has a 26-day uncovered span and a `dated-pages` archive
- **THEN** the dated pages for those days are requested, newest first

#### Scenario: Request limit reached
- **WHEN** the spans need more than 60 requests
- **THEN** the most recent days are fetched, and the rest is reported as not covered

### Requirement: A dated page that redirects means no issue
For `dated-pages` archives, a redirect SHALL NOT be followed and SHALL count as "no issue that day". A
page whose own issue date differs from the requested date SHALL also count as no issue.

#### Scenario: TLDR weekend
- **WHEN** `tldr.tech/ai/2026-11-29` answers 307 to `/ai`
- **THEN** no entries are recorded for that day, and the latest issue is not recorded as that day's sightings

### Requirement: Only backfilled sightings take the publication date
Entries recovered from an archive SHALL become sightings dated by the entry's publication date and marked
`backfill: true`. Live sightings SHALL keep being dated by fetch date. One source SHALL count at most one
sighting per item per day.

#### Scenario: Gate arithmetic after a backfill
- **WHEN** an item was seen in AINews on a date recovered by backfill, 20 days before its live TLDR sighting
- **THEN** the gate sees two channels 20 days apart

#### Scenario: Live entry with an old publication date
- **WHEN** a live fetch contains an entry published 25 days ago
- **THEN** its sighting is dated today, not 25 days ago

### Requirement: What could not be covered is reported once
When a feed's span stays uncovered, because it has no archive, its archive failed or a limit was hit,
the user SHALL be told once. The line is `Scout warning: <display name>: entries from <from> to <to> may
be missed (<reason>).`, within the session-start budget. `/scout:status` SHALL keep showing it for 30 days.

#### Scenario: Feed without an archive after 40 days
- **WHEN** a feed with a 14-day window and no archive was away 40 days
- **THEN** the next startup shows one line naming it and the missed dates

### Requirement: The run summary mentions backfills
When a refresh processed backfilled entries, its TL;DR SHALL say how many days were recovered and from
which sources, by display name.

#### Scenario: Refresh after backfill
- **WHEN** a refresh processed 26 days recovered from TLDR AI
- **THEN** its TL;DR includes `backfilled 26 days (TLDR AI)`
