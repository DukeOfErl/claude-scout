# Spec Delta

## Purpose

Tells the user, in one plain line, what each scout refresh changed, including that it changed nothing,
so a quiet digest can be told apart from a refresh that never ran.

## ADDED Requirements

### Requirement: One line per refresh
When a refresh records a new run, scout SHALL show the user exactly one TL;DR line in the session where
the refresh ran, when it finishes.

#### Scenario: Background refresh finishes
- **WHEN** a forked refresh records a run while the user works in the foreground
- **THEN** the user sees one line starting `Scout refresh:` and nothing else from scout at that moment

### Requirement: The line names what changed in the digest
The line SHALL count and name the digest-level changes since the previous run: new items tracked,
promotions to the shortlist, demotions or rejections, and re-reviews. It SHALL use items' display names,
and name at most three per category, followed by `+N more`.

#### Scenario: Two new, one promoted
- **WHEN** a run tracked Foo and Bar for the first time and moved Baz from watching to shortlisted
- **THEN** the line reads `Scout refresh: 2 new (Foo, Bar), 1 promoted (Baz).`

#### Scenario: Many new items
- **WHEN** a run tracked seven new items
- **THEN** the line names three of them and adds `+4 more`

### Requirement: "No changes" is said, never silence
When a run changed no item's status and tracked no new item, the line SHALL read
`Scout refresh: No changes.`, followed by the number of sightings recorded in parentheses when there
were any.

#### Scenario: Only sightings
- **WHEN** a run recorded 14 sightings of already tracked items and changed no status
- **THEN** the line reads `Scout refresh: No changes (14 sightings recorded).`

### Requirement: Computed from state and kept by the hooks
The line SHALL be computed by comparing item statuses and sightings before the run with those after it.
A model-written summary SHALL NOT replace it. The line SHALL be kept in the hook record, never written
into scout state. `/scout:status` SHALL show the last three.

#### Scenario: Model summary claims a promotion that did not happen
- **WHEN** the run's model-written summary says "Foo promoted" but Foo's status is unchanged
- **THEN** the TL;DR does not mention Foo as promoted

#### Scenario: State files untouched
- **WHEN** the TL;DR is computed
- **THEN** no scout state file is modified by it

### Requirement: Baseline line when there is nothing to compare with
When no earlier snapshot exists, the line SHALL say so and give the number of items tracked.

#### Scenario: First refresh scout can compare from
- **WHEN** the first refresh after install or upgrade records a run with 40 items
- **THEN** the line reads `Scout refresh: first run scout can compare from, 40 items tracked.`

### Requirement: A refresh agent that records no run is reported
When scout's refresh agent stops and no new run was recorded, the user SHALL see
`Scout warning: the refresh ended without recording a run. Run /scout:status.`

#### Scenario: Refresh agent stops early
- **WHEN** the `scout:refresher` agent stops and `run_log` has no new entry
- **THEN** the user sees that warning once

#### Scenario: Another agent stops
- **WHEN** an agent of any other type stops
- **THEN** no warning is shown

### Requirement: Replayed once at the next session start
At the next session start after a run, the most recent TL;DR not yet replayed SHALL be shown once,
prefixed with the run's date, within the session-start budget. A replay older than three days SHALL be
dropped.

#### Scenario: Run finished in a closed session
- **WHEN** a run on 2026-12-08 produced a TL;DR and the user starts a session on 2026-12-09
- **THEN** that session shows `Scout refresh: 2026-12-08: …` once, and later sessions do not

#### Scenario: Two runs before the next session
- **WHEN** two runs finished since the last replay
- **THEN** only the most recent is replayed, with `(1 earlier run: /scout:status)` appended

#### Scenario: Back after a week
- **WHEN** the pending TL;DR is five days old
- **THEN** it is not replayed, and `/scout:status` still shows it

### Requirement: Readable with or without colour
The TL;DR SHALL be shown in cyan and warnings in yellow. The text SHALL carry its meaning with colour
removed.

#### Scenario: No colour rendering
- **WHEN** the ANSI codes are stripped
- **THEN** the TL;DR still starts `Scout refresh:` and a warning still starts `Scout warning:`
