# session-start-notice Specification

## Purpose

Defines what scout says when a session starts. Claude is told when a refresh or a suggestion is due, and
the user is told when scout needs their attention, within a fixed budget so the warnings stay worth
reading.

## Requirements

### Requirement: Runs at startup only
The SessionStart hook SHALL act only when a session starts fresh. It SHALL stay silent when a session
resumes, is cleared, is compacted or is forked.

#### Scenario: Compaction
- **WHEN** a session is compacted
- **THEN** the hook prints nothing

### Requirement: One message grammar
Every line scout shows the user SHALL start with `Scout warning:` (needs action), `Scout refresh:` (a
refresh result) or `Scout:` (information). Warnings SHALL name the action that resolves them. The
meaning SHALL survive with colour removed. Text from state or sources SHALL have control characters
removed before it is shown.

#### Scenario: Colour stripped
- **WHEN** a warning and a refresh line are shown with ANSI codes removed
- **THEN** they still read `Scout warning: …` and `Scout refresh: …`

#### Scenario: Escape sequence in an item name
- **WHEN** an item name contains an escape sequence
- **THEN** the line shows the name without it

### Requirement: Noise budget
At most three scout lines SHALL be shown at a session start. Any further lines are summarised as
`Scout: N more, see /scout:status`. Lines SHALL be ranked: persistence failure or unreadable state, source failure, upgrade
leftovers, uncovered gaps, silence, then information. Every line except a persistence failure SHALL be
shown at most once per day.

#### Scenario: Five notices pending
- **WHEN** five notices apply at a session start
- **THEN** the three highest-ranked are shown, followed by `Scout: 2 more, see /scout:status`

#### Scenario: Second session the same day
- **WHEN** a second session starts on the same day and only a silence warning applies
- **THEN** nothing is shown to the user

### Requirement: Setup hint before onboarding
When no `profile.json` exists, the hook SHALL show `Scout: installed. Run /scout:suggest to set up.` at
most once per day. It SHALL show nothing else.

#### Scenario: Fresh install
- **WHEN** a session starts after install and the state directory is empty or missing
- **THEN** the user sees the setup line once that day, and Claude receives no context

### Requirement: Refresh-due context
When `state.json.last_checked` is missing or at least one day old, the hook SHALL tell Claude, as
context only, that a refresh is due. The context SHALL say when to start it: after the day's fetch
completes when fetching is on, otherwise at the first natural pause.

#### Scenario: Last refresh yesterday
- **WHEN** a session starts and `last_checked` is yesterday's date
- **THEN** Claude receives a context line saying the refresh is due, and the user sees nothing from this rule

### Requirement: Suggestion-due context
When an item is eligible and the minimum-days setting has passed since the last suggestion, the hook
SHALL tell Claude that a suggestion is due. The context SHALL give the days since the last suggestion,
the setting and the eligible count.

#### Scenario: Cap passed, items eligible
- **WHEN** the setting is 7, the last suggestion was 12 days ago and 16 items are eligible
- **THEN** Claude's context says a suggestion is due and gives 12, 7 and 16

### Requirement: Silence warning counts active days
Silence SHALL be counted in days on which a session started. Counting runs from the later of the last
suggestion and the first day an item was eligible. The warning SHALL be shown when the count reaches
the larger of 7 and twice the minimum-days setting.

#### Scenario: Back from three weeks away
- **WHEN** the user had sessions on 2 days since the last suggestion, spread over 3 weeks
- **THEN** no silence warning is shown

#### Scenario: Items eligible, none offered
- **WHEN** 16 items are eligible, the setting is 3, and sessions started on 7 days since the last suggestion
- **THEN** the user sees `Scout warning: 16 items eligible, none offered for 7 active days. Run /scout:suggest.`

### Requirement: Persistence-failure warning
When the commit hook has recorded that state is not being committed, the user SHALL see the date it
began, the reason, and the action that fixes it at every session start, until a commit succeeds.

#### Scenario: Rebase in progress
- **WHEN** the commit hook recorded on 2026-12-03 that the state repository is mid-rebase
- **THEN** each session start shows `Scout warning: state not committed since 2026-12-03 (rebase in progress). Finish or abort the rebase; scout commits at the next turn.`

### Requirement: Unreadable state is reported, never treated as empty
When `state.json` does not parse, the hook SHALL show a warning naming the file and, if the state is
committed, the last good commit. It SHALL NOT tell Claude a refresh is due.

#### Scenario: Truncated state.json
- **WHEN** `state.json` does not parse
- **THEN** the user sees a warning naming the file and the last commit that contains a valid copy, and Claude receives no refresh-due context

### Requirement: Leftover 0.1.0 pieces are reported in one notice
When the user's settings still run the 0.1.0 `check-due.sh` hook, or a `scout` user skill still exists,
the hook SHALL show one warning naming each leftover and the README's upgrade section. It SHALL only
read settings, never write them.

#### Scenario: Old hook and old skill present
- **WHEN** `~/.claude/settings.json` runs `scout/check-due.sh` and `~/.claude/skills/scout/SKILL.md` exists
- **THEN** one warning names both and points to the upgrade steps, and no file is changed

### Requirement: Project context without running git
When the session's working directory belongs to a git project, the hook SHALL give Claude the project
path and a hash of its summary source. It SHALL find these by reading files, without running `git` in
the working directory.

#### Scenario: Linked worktree
- **WHEN** a session starts in a linked worktree of a tracked project
- **THEN** Claude receives the main checkout's path as the project, and no git process is started in the worktree

### Requirement: Never blocks or fails the session
The hook SHALL always exit 0 and finish within a few seconds. It SHALL treat a non-regular file in
place of a state file as unreadable, without blocking.

#### Scenario: FIFO in place of state.json
- **WHEN** `state.json` is a named pipe
- **THEN** the hook does not block, reports the file as unreadable, and exits 0
