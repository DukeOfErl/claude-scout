# Spec Delta

## MODIFIED Requirements

### Requirement: Push is asked, never automatic
No hook SHALL push, except under the auto-push requirement. A foreground command MAY ask to push at most
once per conversation. Before asking, it SHALL fetch, then show the remote, every outgoing commit and a
diffstat. It SHALL push only on an explicit yes. Background runs SHALL only report local unpushed counts.

#### Scenario: Two commits ahead
- **WHEN** `/scout:status` runs and the branch is two scout commits ahead
- **THEN** the question lists both commits with a diffstat, and pushes only if the user says yes

#### Scenario: Auto-push off
- **WHEN** the auto-push setting is off or unset
- **THEN** no hook pushes, and the ask-first rule applies

## ADDED Requirements

### Requirement: Auto-push only when every check passes at push time
With auto-push on, scout SHALL push after a successful commit only if all of these hold, checked
immediately before the push:
- every outgoing commit changes only the three state files and `.gitignore`;
- the push URL resolves to the repository whose visibility was checked;
- that repository is a private GitHub repository owned by the authenticated `gh` user.

Scout SHALL never force-push.

#### Scenario: All checks pass
- **WHEN** auto-push is on, a scout commit is made, and all checks pass
- **THEN** the branch is pushed to its upstream without asking

#### Scenario: A commit touched another file
- **WHEN** an outgoing commit added and later removed a file other than the allowed four
- **THEN** nothing is pushed, and the next foreground command asks under the ask-first rule

#### Scenario: Repository owned by an organisation
- **WHEN** the upstream is a private repository owned by an organisation
- **THEN** nothing is pushed automatically, and the user is told once why

#### Scenario: Visibility cannot be verified
- **WHEN** `gh` is missing or not authenticated
- **THEN** nothing is pushed automatically, and the user is told once why

### Requirement: Auto-push does not stall the session
The push SHALL run in a process detached from the end-of-turn hook, under its own lock and time limit.
Its failures SHALL be recorded and shown like commit failures.

#### Scenario: Slow network
- **WHEN** the remote takes 20 seconds to answer
- **THEN** the turn ends at once, and the push completes or its failure is recorded

### Requirement: Creating the state repository
When the user chooses to create the repository, scout SHALL check that a git name and email are set. It
SHALL then initialise `~/.scout/` with an allowlist `.gitignore` admitting only the three state files and
itself, and make a first commit. When `gh` is authenticated, it SHALL also create a private repository
owned by that user, push, and verify the repository's visibility. All of this SHALL happen in one
approved step.

#### Scenario: gh available
- **WHEN** the user chooses to create, git identity is set and `gh` is authenticated
- **THEN** one approval covers creation, a private `scout-state` repository exists afterwards, and its visibility is verified as private

#### Scenario: Git identity missing
- **WHEN** no git user name or email is configured
- **THEN** nothing is created, and the user is told the two commands that set them
