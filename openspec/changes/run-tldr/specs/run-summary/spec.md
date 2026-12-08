# Spec Delta

## Purpose

Tells the user, in one plain line, what each scout refresh changed, including that it changed nothing,
so a quiet digest can be told apart from a refresh that never ran.

## ADDED Requirements

### Requirement: One line per refresh
When a refresh records a new run, scout SHALL show the user exactly one TL;DR line in the session where
the refresh ran, at the moment the refresh finishes.

#### Scenario: Background refresh finishes
- **WHEN** a forked refresh records a run while the user works in the foreground
- **THEN** the user sees one line starting `Scout refresh:` and nothing else from scout at that moment

### Requirement: The line names what changed in the digest
The line SHALL count and name the digest-level changes since the previous run: new items tracked, items
promoted to the shortlist, items demoted or rejected, and items re-reviewed. Names SHALL be cut off
after three per category with "+N more", so the line stays on one line.

#### Scenario: Two new, one promoted
- **WHEN** a run tracked Foo and Bar for the first time and moved Baz from watching to shortlisted
- **THEN** the line reads `Scout refresh: 2 new (Foo, Bar), 1 promoted (Baz).`

#### Scenario: Many new items
- **WHEN** a run tracked seven new items
- **THEN** the line names three of them and adds `+4 more`

### Requirement: "No changes" is said, never silence
When a run changed no item's status and tracked no new item, the line SHALL read `Scout refresh: No
changes.`. It MAY add the number of sightings recorded in parentheses.

#### Scenario: Only sightings
- **WHEN** a run recorded 14 sightings of already tracked items and changed no status
- **THEN** the line reads `Scout refresh: No changes (14 sightings recorded).`

### Requirement: Computed from state, not written by the model
The line SHALL be computed by comparing item statuses and sightings recorded before the run with those
after it. A model-written summary SHALL NOT replace it. The computed line SHALL be stored on the run's
`run_log` entry as `tldr`.

#### Scenario: Model summary claims a promotion that did not happen
- **WHEN** the run's model-written summary says "Foo promoted" but Foo's status is unchanged
- **THEN** the TL;DR does not mention Foo as promoted

### Requirement: First run has a baseline line
When no earlier snapshot exists, the line SHALL say that this is the first run it can compare from and
give the number of items tracked.

#### Scenario: First refresh after install
- **WHEN** the first refresh after install records a run with 40 items
- **THEN** the line reads `Scout refresh: first run since install, 40 items tracked.`

### Requirement: A refresh that records no run is reported
When a refresh run ends without recording a new run, the user SHALL see a one-line warning in yellow
that the refresh ended without recording a run, pointing to `/scout:status`.

#### Scenario: Refresh agent stops early
- **WHEN** the refresh subagent stops and `run_log` has no new entry
- **THEN** the user sees one yellow line saying the refresh did not record a run

### Requirement: Replayed once at the next session start
At the next session start after a run, the most recent TL;DR not yet replayed SHALL be shown to the user
once, in dim cyan, prefixed with the run's date. It SHALL NOT be shown again in later sessions.

#### Scenario: Run finished in a session the user closed
- **WHEN** a run on 2026-12-08 produced a TL;DR and the user starts a new session on 2026-12-09
- **THEN** that session shows the line once in dim cyan with `2026-12-08`, and the session after shows nothing for it

#### Scenario: Two runs before the next session
- **WHEN** two runs finished since the last replay
- **THEN** only the most recent run's line is replayed, followed by `(1 earlier run: /scout:status)`

### Requirement: Distinct from warnings
The TL;DR SHALL use a dim cyan colour and warnings SHALL stay yellow. The text SHALL also read
correctly where colour is not rendered.

#### Scenario: No colour rendering
- **WHEN** the ANSI codes are stripped
- **THEN** the line still starts `Scout refresh:` and warnings still start `Scout:` with a warning word
