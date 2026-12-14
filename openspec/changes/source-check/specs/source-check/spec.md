# Spec Delta

## Purpose

Tells the user when a source scout depends on has stopped working, or cannot support the traction gate,
before weeks of missed sightings show up as an oddly quiet digest.

## ADDED Requirements

### Requirement: Per-source checks
For each source with a fetchable URL, the check SHALL determine whether it is reachable, parseable into
entries, dated per entry and fresh for its cadence. It SHALL report the median days between entries, the
window depth (days back to the oldest entry) and whether an archive is configured.

#### Scenario: Healthy feed
- **WHEN** a feed answers 200 with 20 dated entries, newest 1 day old, median gap 1 day
- **THEN** its verdict is pass, with cadence and window depth reported

#### Scenario: Source without a URL
- **WHEN** a source has no fetchable URL, such as pasted briefs
- **THEN** it is listed as not checked, with no verdict

### Requirement: Source kinds
A source SHALL be of kind `feed` (the default) or `snapshot`, a listing of current state without
per-entry dates. A snapshot's sightings SHALL be dated by fetch date, and it SHALL report no cadence or
window depth.

#### Scenario: GenAI PM as a snapshot
- **WHEN** the GenAI PM listing parses into undated entries and is declared `snapshot`
- **THEN** its verdict is warn ("snapshot: no dates, so no cadence, window or backfill"), shown only in `/scout:status`

### Requirement: What makes a source fail
A source SHALL fail in any of these cases:
- it is unreachable or answers with an error status;
- no entries can be parsed;
- it is a discovery `feed` with no per-entry dates;
- it is a `feed` whose newest entry is older than four times its median gap and at least 14 days old;
- it is a `snapshot` whose set of item links has not changed for 14 days.

#### Scenario: Dead feed
- **WHEN** a feed's host does not resolve or answers 404
- **THEN** its verdict is fail with "not reachable" and the status or error

#### Scenario: Undated discovery feed
- **WHEN** a discovery source of kind `feed` parses into entries but none carries a date
- **THEN** its verdict is fail with "entries are not dated"

#### Scenario: Frozen feed that still answers 200
- **WHEN** a feed answers 200, its newest entry is 90 days old and its median gap is 1 day
- **THEN** its verdict is fail with "no new entry for 90 days"

#### Scenario: Frozen snapshot
- **WHEN** a snapshot's item links have been identical on every fetch for 14 days
- **THEN** its verdict is fail with "listing unchanged for 14 days"

### Requirement: What makes a source warn
A `feed` SHALL warn if fewer than 80% of its entries are dated, if its newest entry is older than twice
its median gap, or if its window depth is under 7 days.

#### Scenario: Shallow window
- **WHEN** a feed's entries reach back only 4 days
- **THEN** its verdict is warn with "window 4 days: a longer absence loses entries"

### Requirement: Discovery sources are checked together
The check SHALL fail when fewer than two discovery sources pass or warn. Overlap SHALL be measured as the
share of outbound links seen in at least two discovery sources. The check SHALL warn when overlap is
below a threshold calibrated on recorded feeds, and report it.

#### Scenario: Single discovery source
- **WHEN** only one discovery source is configured, or only one does not fail
- **THEN** the overall verdict is fail with "the traction gate needs two independent discovery sources"

#### Scenario: Overlap reported
- **WHEN** three discovery sources do not fail
- **THEN** the report gives the overlap as a percentage and the number of shared links

### Requirement: Overall verdict and stored result
The overall verdict SHALL be the worst of all verdicts. Each run SHALL store its full result, with its
time, where the refresh and `/scout:status` can read it.

#### Scenario: One warn, rest pass
- **WHEN** one source warns and all others pass
- **THEN** the overall verdict is warn

### Requirement: The default profile is quiet
Checked against recorded fixtures of the default sources, the shipped default profile SHALL produce no
fail verdict and no warning line at session start.

#### Scenario: Default install
- **WHEN** the check runs on recorded healthy fixtures of the defaults
- **THEN** no `Scout warning:` line results

### Requirement: When the check runs
The check SHALL run when onboarding writes the source list, whenever the list in `profile.json` changes,
and once a day after the fetch. With fetching off it SHALL NOT run automatically, and `/scout:status`
SHALL say so.

#### Scenario: User adds a source
- **WHEN** Claude writes `profile.json` with a new source
- **THEN** the check runs on the new list before the turn continues, and Claude receives the result

#### Scenario: Unrelated profile edit
- **WHEN** `profile.json` is written but its sources are unchanged
- **THEN** the check does not run

### Requirement: Failures reported clearly, with what to do
A failing source SHALL be reported as one line of the form `Scout warning: <display name> failing: <reason>. <action>`. The action SHALL say that scout retries daily, and how to replace or fix the source. Lines SHALL follow the session-start budget, once a day per source.

#### Scenario: Daily check found a dead feed
- **WHEN** the daily check failed TLDR AI with 404
- **THEN** the next startup shows `Scout warning: TLDR AI failing: not reachable (HTTP 404). Scout retries daily; to replace it, ask Claude to change scout's sources.`

#### Scenario: Host not approved
- **WHEN** a source's host is not approved
- **THEN** the line says to add the host under extra feed hosts in the plugin's settings dialog

### Requirement: Tests prove the fail verdicts fire first
The check's tests SHALL run without network access, on recorded or synthetic feeds. Before any pass
verdict is trusted, the suite SHALL show that a dead feed, an undated discovery feed, a frozen snapshot
and a single discovery source each produce fail, and SHALL abort if any does not.

#### Scenario: Canary first
- **WHEN** the test suite runs
- **THEN** the four fail cases run first, and the suite aborts if any of them does not produce fail
