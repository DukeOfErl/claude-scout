# Spec Delta

## MODIFIED Requirements

### Requirement: Push is asked, never automatic
No hook SHALL push, except under the auto-push requirement. A foreground command MAY ask to push at most
once per conversation. It SHALL fetch first, show the remote and every outgoing commit, name commits that
are not scout's, and push only on an explicit yes. Background runs SHALL only report local unpushed
counts.

#### Scenario: Shared repository with other commits ahead
- **WHEN** `/scout:status` runs and the branch is two scout commits and one other commit ahead
- **THEN** the question lists all three commits, names the non-scout one, and pushes only if the user says yes

#### Scenario: Dedicated repository with auto-push off
- **WHEN** the repository is dedicated but the auto-push setting is off
- **THEN** no hook pushes, and the ask-first rule applies

## ADDED Requirements

### Requirement: Auto-push for a dedicated private repository
With the auto-push setting on, the commit hook SHALL push after a successful commit only if the
repository is dedicated, its upstream is a GitHub repository verified private within the last day, and
every outgoing commit is a scout commit. It SHALL never force-push.

#### Scenario: All conditions hold
- **WHEN** a dedicated repository with a verified-private upstream gets a scout commit and auto-push is on
- **THEN** the hook pushes that branch to its upstream without asking

#### Scenario: A manual commit is ahead
- **WHEN** the outgoing commits include one that is not a scout commit
- **THEN** the hook does not push, and the next foreground command asks under the ask-first rule

#### Scenario: Visibility cannot be verified
- **WHEN** `gh` is missing or not authenticated
- **THEN** the hook does not push, and the user is told once why auto-push is inactive

### Requirement: A dedicated repository is recognised by its contents
A repository SHALL count as dedicated only if its top level is the state directory, and it tracks
nothing but the three state files and `.gitignore`.

#### Scenario: Config repository
- **WHEN** the state directory is `~/.claude/scout/` inside the repository at `~/.claude`
- **THEN** it is not dedicated, whatever the setting says

### Requirement: Creating a private state repository
When the user chooses to create one, scout SHALL initialise the state directory as a repository with an
allowlist `.gitignore` admitting only the three state files and itself, and SHALL make a first commit. It
SHALL create a private GitHub repository and push only when `gh` is authenticated, after stating the
repository name and visibility to the user.

#### Scenario: gh available
- **WHEN** the user chooses to create a repository and `gh` is authenticated
- **THEN** a private repository is created, the first commit is pushed, and its visibility is verified as private afterwards

#### Scenario: gh missing
- **WHEN** `gh` is not installed
- **THEN** only the local repository is created, and the user is told how to add a private remote

### Requirement: "No backup" is respected
When `profile.json.state_backup.mode` is `none`, the commit hook SHALL NOT commit, even if the state
directory is inside a repository.

#### Scenario: State inside a repository, user said no
- **WHEN** the state directory lies in a repository and the user chose no backup
- **THEN** state changes are never committed by scout
