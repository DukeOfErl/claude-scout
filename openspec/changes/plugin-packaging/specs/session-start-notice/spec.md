# Spec Delta

## Purpose

Defines what scout says when a session starts: what Claude is told (a refresh or a suggestion is due)
and what the user is told directly (scout has gone quiet, or state is not being saved).

## ADDED Requirements

### Requirement: Silent when there is nothing to say
The SessionStart hook SHALL print nothing and exit successfully when no notice applies. That covers a
missing state directory and a fresh install with no state.

#### Scenario: Fresh install, no state
- **WHEN** a session starts and `~/.claude/scout/` does not exist
- **THEN** the hook produces no output and exits 0

### Requirement: Refresh-due context
When `state.json.last_checked` is missing, unreadable or at least one day old, the hook SHALL tell Claude,
as context only, that a refresh is due and that it should start `/scout:refresh` at the first natural
pause.

#### Scenario: Last refresh yesterday
- **WHEN** a session starts and `last_checked` is yesterday's date
- **THEN** Claude receives a context line saying the refresh is due, and the user sees nothing from this rule

### Requirement: Suggestion-due context
When at least one item is eligible and the minimum-days setting has passed since the last suggestion, the
hook SHALL tell Claude that a suggestion is due. It SHALL include the days since the last one, the
setting and the eligible count, and point to the suggest command's timing rules.

#### Scenario: Cap passed, items eligible
- **WHEN** the setting is 7, the last suggestion was 12 days ago and 16 items are eligible
- **THEN** Claude's context says a suggestion is due and gives 12, 7 and 16

### Requirement: Silence warning to the user
When nothing has been suggested for 7 days, or nothing ever has while items are eligible, the hook SHALL
show the user a yellow message that scout may not be firing and to run `/scout:status`.

#### Scenario: Seven quiet days
- **WHEN** the last suggestion was 7 or more days ago
- **THEN** the user sees one yellow line naming the number of days and `/scout:status`

#### Scenario: Fresh install with nothing eligible
- **WHEN** no suggestion was ever made and no item is eligible
- **THEN** no warning is shown

### Requirement: Persistence-failure warning to the user
When the state-commit hook has recorded that state is not being committed, the SessionStart hook SHALL
show the user a yellow line with the date it began and the reason. It SHALL keep showing it at every
session start until a commit succeeds.

#### Scenario: Commit refused during a rebase
- **WHEN** the state-commit hook recorded on 2026-12-03 that the state repo was mid-rebase
- **THEN** each session start shows a yellow line saying state has not been committed since 2026-12-03, because of a rebase in progress

### Requirement: Leftover 0.1.0 hook is reported
When the user's settings still run the 0.1.0 `check-due.sh` hook, the SessionStart hook SHALL show a
yellow line once per session naming the entry to remove. It SHALL only read settings, never write them.

#### Scenario: Old hook still configured
- **WHEN** `~/.claude/settings.json` has a SessionStart command that runs `scout/check-due.sh`
- **THEN** the user sees one yellow line naming that entry and the README's upgrade section, and the settings file is unchanged

### Requirement: Never blocks or fails the session
The hook SHALL always exit 0 and SHALL finish within a few seconds. A corrupt or partial state file
SHALL be treated as missing, never as a reason to fail.

#### Scenario: state.json is truncated
- **WHEN** `state.json` does not parse
- **THEN** the hook treats it as empty, says a refresh is due, and exits 0
