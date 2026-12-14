# state-persistence Specification

## Purpose

Keeps a version history of scout's state in a repository the user opened for it. It does this by
mechanism rather than by instruction, without committing anything but scout's own state files, without
running programs a repository could plant, and without publishing anything unasked.

## Requirements

### Requirement: Commits only in a repository opened for scout
Scout SHALL commit only when the state directory is itself the top level of a git repository. It SHALL
NOT commit into a repository found by searching parent directories. A repository the user created at
onboarding, or cloned into the state directory to restore it, counts.

#### Scenario: State directory inside a dotfiles repository
- **WHEN** `~/.scout/` is not a repository but the home directory is one
- **THEN** no commit is made and nothing is recorded

#### Scenario: Restored on a new machine
- **WHEN** the user cloned their state repository into `~/.scout/`
- **THEN** state changes are committed to it

### Requirement: State is committed at the end of turns
At the end of every main-thread turn and every subagent run, a hook SHALL commit those of `state.json`,
`digest.md` and `profile.json` that changed. Each commit message SHALL start with `scout:`.

#### Scenario: Refresh changed all three files
- **WHEN** a forked refresh finishes having changed all three files
- **THEN** one commit containing exactly those three files is made

#### Scenario: Nothing changed
- **WHEN** a turn ends and no state file differs from HEAD
- **THEN** no commit is made and the hook produces no output

### Requirement: Only scout's own files, by explicit path
The hook SHALL stage and commit only the three state files, by path. Nothing else the user had staged
SHALL enter the commit.

#### Scenario: User had another file staged
- **WHEN** the user has `notes.md` staged in the state repository and `state.json` changed
- **THEN** the commit contains only `state.json`, and `notes.md` stays staged

### Requirement: The repository is checked before git runs
Before running git, the hook SHALL check three things: `.git` is a directory, not a gitfile; there is no
`commondir` redirect; and the repository's own config holds only allowlisted keys. If any check fails,
the hook SHALL refuse to commit and record the reason, naming the offending key or file.

#### Scenario: fsmonitor planted in the repository config
- **WHEN** `~/.scout/.git/config` sets `core.fsmonitor`
- **THEN** no git command runs, and the user is warned that the repository config holds an unexpected key, `core.fsmonitor`

#### Scenario: .git is a gitfile
- **WHEN** `~/.scout/.git` is a file pointing elsewhere
- **THEN** no git command runs, and the reason is recorded

### Requirement: Git runs without repository-supplied programs
Scout's git commands SHALL run with inherited `GIT_*` environment variables removed, with an explicit git
directory and work tree, with the filesystem monitor disabled, with no hooks directory and with commit
signing off. No program named by the repository SHALL run.

#### Scenario: Inherited GIT_DIR
- **WHEN** Claude Code was started with `GIT_DIR` pointing at a project repository
- **THEN** the commit still goes only to `~/.scout/.git`

### Requirement: Secret-like content is not committed
The hook SHALL refuse to commit when a state file contains a private-key block or a common access-token
pattern. It SHALL record which file matched and which pattern, never the matched text.

#### Scenario: Token copied into the digest
- **WHEN** `digest.md` contains a string shaped like a GitHub token
- **THEN** no commit is made, and the user is warned which file and which pattern matched

### Requirement: Never on an unsafe repository state
The hook SHALL NOT commit while a rebase, merge, cherry-pick or revert is in progress, on a detached HEAD,
or while a state JSON file does not parse. In-progress operations SHALL be reported before a detached
HEAD. Unparsable JSON SHALL be recorded as a failure if it persists past the turn after the one where it
appeared.

#### Scenario: Rebase in progress
- **WHEN** state changed and the repository is mid-rebase
- **THEN** no commit is made and "rebase in progress" is recorded

#### Scenario: Half-written state
- **WHEN** `state.json` does not parse at the end of one turn and parses at the end of the next
- **THEN** nothing is recorded, and the next turn's commit goes ahead

### Requirement: Failures are recorded and shown with an action
When a commit is refused or fails, the hook SHALL record the first date and the reason where only hooks
write. It SHALL tell the user once at that moment, then at each session start. It SHALL NOT retry within
the turn, remove locks or change repository configuration. A successful commit SHALL clear the record.

#### Scenario: index.lock held
- **WHEN** the commit fails because `index.lock` exists
- **THEN** the lock is left alone, and the user is told that another git process holds the state repository, to close it, and that scout retries at the next turn

### Requirement: Hooks never write scout state
Hooks SHALL NOT write to the state files or create files in the state directory. Git writes inside its
own repository are the only exception. Hook-owned records SHALL live in the plugin's data directory.

#### Scenario: After a refresh
- **WHEN** a refresh finishes and the hooks run
- **THEN** the only files they changed are under the plugin data directory and the state repository's `.git`

### Requirement: The commit hook never blocks the session
The hook SHALL always exit 0. It SHALL NOT return output that makes Claude continue or that stops the
session, including added context.

#### Scenario: Git missing
- **WHEN** `git` is not installed
- **THEN** the hook exits 0 silently

### Requirement: Push is asked, never automatic
No hook SHALL push. A foreground command MAY ask to push at most once per conversation. Before asking, it
SHALL fetch, then show the remote, every outgoing commit and a diffstat. It SHALL push only on an
explicit yes. Background runs SHALL only report local unpushed counts.

#### Scenario: Two commits ahead
- **WHEN** `/scout:status` runs and the branch is two scout commits ahead
- **THEN** the question lists both commits with a diffstat, and pushes only if the user says yes

### Requirement: Never push to a public remote
Scout SHALL NOT push state to a remote it knows to be public. When visibility cannot be determined, the
push question SHALL say so.

#### Scenario: Public GitHub remote
- **WHEN** the state repository's remote is a public GitHub repository
- **THEN** scout does not offer to push, and says why

### Requirement: No foreign material in state
Commands SHALL NOT copy into scout state any material the user keeps apart from their code repositories,
such as a private planning repository or personal, financial or HR matters.

#### Scenario: Private planning repository nearby
- **WHEN** a project's fit note is derived and a private planning repository exists beside the code
- **THEN** the note is written from the code repository's own files only
