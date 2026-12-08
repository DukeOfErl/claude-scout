# Spec Delta

## Purpose

Keeps a version history of scout's state in a repository the user owns, by mechanism rather than by
instruction, without ever committing anything but scout's own state files or publishing them unasked.

## ADDED Requirements

### Requirement: State is committed by a hook after state changes
At the end of every main-thread turn and every subagent run, a hook SHALL commit those of `state.json`,
`digest.md` and `profile.json` that changed, if the state directory is inside a git repository of the
user's own.

#### Scenario: Refresh changed all three files
- **WHEN** a background refresh finishes having changed `state.json`, `digest.md` and `profile.json`
- **THEN** one commit containing exactly those three files is made, with a message starting `scout:`

#### Scenario: Nothing changed
- **WHEN** a turn ends and no state file differs from HEAD
- **THEN** no commit is made and the hook produces no output

### Requirement: Only scout's own files, only by explicit path
The hook SHALL stage and commit only the eligible state files, named by path. A file is eligible if it
is tracked, or untracked and not ignored. Nothing else the user had staged SHALL enter the commit.

#### Scenario: User had other changes staged
- **WHEN** the user has `notes.md` staged in the same repository and `state.json` changed
- **THEN** the commit contains only `state.json`, and `notes.md` stays staged

#### Scenario: State file ignored
- **WHEN** `digest.md` is untracked and ignored by `.gitignore`
- **THEN** it is never committed

### Requirement: Never into the plugin's own repository or cache
The hook SHALL NOT commit when the state directory is inside the plugin's install location, inside a
checkout of the scout source repository, or not inside any repository.

#### Scenario: No repository
- **WHEN** `~/.claude/scout/` is not inside a git working tree
- **THEN** the hook does nothing and records nothing

### Requirement: Never on an unsafe repository state
The hook SHALL NOT commit while a rebase, merge, cherry-pick or revert is in progress, on a detached
HEAD, or while any state JSON file fails to parse. In-progress operations SHALL be checked first and
reported in preference to a detached HEAD.

#### Scenario: Rebase in progress
- **WHEN** state changed and the repository is mid-rebase
- **THEN** no commit is made and the reason recorded is "rebase in progress"

#### Scenario: Half-written state
- **WHEN** `state.json` does not parse at the end of a turn
- **THEN** no commit is made, and the next turn end tries again

### Requirement: Failures are recorded and shown, never worked around
When a commit is refused or fails, the hook SHALL record the first date and the reason in a file only
the hooks write. It SHALL NOT retry within the turn, remove locks or change repository configuration. A
successful commit SHALL clear the record.

#### Scenario: index.lock held
- **WHEN** the commit fails because `index.lock` exists
- **THEN** the date and reason are recorded, the lock is left alone, and the user sees the failure at once and at each session start until a commit succeeds

### Requirement: The commit hook never blocks the session
The hook SHALL always exit 0 and SHALL NOT return output that makes Claude continue or stops the
session.

#### Scenario: Git missing
- **WHEN** `git` is not installed
- **THEN** the hook exits 0 silently

### Requirement: Push is asked, never automatic
No hook SHALL push. A foreground command MAY ask to push at most once per conversation. It SHALL fetch
first, show the remote and every outgoing commit, name commits that are not scout's, and push only on an
explicit yes. Background runs SHALL only report local unpushed counts.

#### Scenario: Shared repository with other commits ahead
- **WHEN** `/scout:status` runs and the branch is two scout commits and one other commit ahead
- **THEN** the question lists all three commits, names the non-scout one, and pushes only if the user says yes

### Requirement: Never push to a public remote
Scout SHALL NOT push state to a remote it knows to be public. When visibility cannot be determined, the
push question SHALL say so.

#### Scenario: Public GitHub remote
- **WHEN** the state repository's remote is a public GitHub repository
- **THEN** scout does not offer to push, and says why

### Requirement: No foreign material in state
Commands SHALL NOT copy into scout state any material the user keeps apart from their code repositories,
such as a private planning repository or personal, financial or HR matters.

#### Scenario: Private planning repo nearby
- **WHEN** a project's fit note is derived and a private planning repo exists beside the code
- **THEN** the note is written from the code repository's own files only
