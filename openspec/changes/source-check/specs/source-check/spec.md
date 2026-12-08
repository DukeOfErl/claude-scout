# Spec Delta

## Purpose

Tells the user when a source scout depends on has stopped working, or cannot support the traction gate,
before weeks of missed sightings show up as an oddly quiet digest.

## ADDED Requirements

### Requirement: Per-source checks
For each source with a fetchable URL, the check SHALL determine whether it is reachable, parseable into
entries, dated per entry and fresh for its own cadence. It SHALL also report the median days between
entries, the window depth (days from now back to the oldest entry) and whether an archive is configured.

#### Scenario: Healthy feed
- **WHEN** a feed answers 200 with 20 entries, all dated, newest 1 day old, median gap 1 day
- **THEN** its verdict is pass, with cadence 1 day and window depth reported

#### Scenario: Source without a URL
- **WHEN** a source has no fetchable URL, such as pasted briefs
- **THEN** it is listed as not checked, with no verdict

### Requirement: What makes a source fail
A source SHALL fail if it is unreachable or answers with an error status, if no entries can be parsed,
if it is a discovery source with no per-entry dates, or if its newest entry is older than four times its
median gap and at least 14 days old.

#### Scenario: Dead feed
- **WHEN** a feed's host does not resolve or answers 404
- **THEN** its verdict is fail with the reason "not reachable" and the status or error

#### Scenario: Undated discovery feed
- **WHEN** a discovery source parses into entries but none carries a date
- **THEN** its verdict is fail with the reason "entries are not dated"

#### Scenario: Frozen feed that still answers 200
- **WHEN** a feed answers 200 but its newest entry is 90 days old and its median gap is 1 day
- **THEN** its verdict is fail with the reason "no new entry for 90 days"

### Requirement: What makes a source warn
A source SHALL warn if fewer than 80% of its entries are dated, if its newest entry is older than twice
its median gap, or if its window depth is under 7 days.

#### Scenario: Shallow window
- **WHEN** a feed's entries reach back only 4 days
- **THEN** its verdict is warn with "window 4 days: a longer absence loses entries"

### Requirement: Discovery sources are checked together
The check SHALL fail when fewer than two discovery sources pass. It SHALL measure overlap as the share of
linked targets seen in at least two discovery sources, and warn when the overlap is below a threshold
calibrated on recorded feeds and stated in the report.

#### Scenario: Single discovery source
- **WHEN** only one discovery source is configured, or only one passes
- **THEN** the overall verdict is fail with "the traction gate needs two independent discovery sources"

#### Scenario: Overlap reported
- **WHEN** three discovery sources pass
- **THEN** the report gives the overlap as a percentage and the number of shared targets

### Requirement: Overall verdict and stored result
The overall verdict SHALL be the worst of all source and cross-source verdicts. Each run SHALL store its
full result, with the time it ran, where the refresh and `/scout:status` can read it.

#### Scenario: One warn, rest pass
- **WHEN** one source warns and all others pass
- **THEN** the overall verdict is warn

### Requirement: When the check runs
The check SHALL run when onboarding writes the source list, whenever the source list in `profile.json`
changes, and once a day after the daily fetch. With feed fetching turned off it SHALL NOT run
automatically, and `/scout:status` SHALL say so.

#### Scenario: User adds a source
- **WHEN** Claude writes `profile.json` with a new source
- **THEN** the check runs on the new list before the turn continues, and its result is given to Claude

#### Scenario: Unrelated profile edit
- **WHEN** `profile.json` is written but its sources are unchanged
- **THEN** the check does not run

### Requirement: Failures reported clearly and concisely
Each failing source SHALL be reported to the user in one yellow line: the source name, `FAIL`, and the
reason in plain words. At most three lines SHALL be shown, then `+N more: /scout:status`. Warnings SHALL
appear only in `/scout:status` and the refresh's run log.

#### Scenario: Daily check found a dead feed
- **WHEN** the daily check failed `tldr-ai` with 404
- **THEN** the next session start shows `Scout source check: tldr-ai FAIL, not reachable (HTTP 404). Details: /scout:status`

#### Scenario: Repeated failure
- **WHEN** the same source has failed for several days
- **THEN** its line is shown at the first session start of each day, not at every session start

### Requirement: Tests use recorded feeds
The check's tests SHALL run without network access, on recorded feeds. Before the passing cases, the
suite SHALL show that a dead feed, an undated discovery feed and a single discovery source each produce
fail.

#### Scenario: Canary first
- **WHEN** the test suite runs
- **THEN** the three fail cases run and pass before any pass-verdict assertion is trusted, and the suite aborts if any of them does not produce fail
