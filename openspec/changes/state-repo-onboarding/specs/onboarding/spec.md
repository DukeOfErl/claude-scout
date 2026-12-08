# Spec Delta

## MODIFIED Requirements

### Requirement: Onboarding questions in one dialog
Onboarding SHALL ask, in one dialog, for learning goals (multi-select, 1–3, free text allowed), for
sources (use defaults, or make changes), and for state backup. It SHALL NOT ask for the suggestion
cadence, which is a plugin setting.

#### Scenario: Questions asked
- **WHEN** onboarding runs
- **THEN** the dialog holds exactly the learning-goals, sources and state-backup questions, and states that the suggestion cadence is in `/config`

## ADDED Requirements

### Requirement: Backup choices depend on where the state lives
When the state directory is not inside a git repository, the backup question SHALL offer "create a new
private repository" and "no backup". When it is inside one, it SHALL offer "use this repository",
naming it, and "no backup". The choice SHALL be recorded in `profile.json.state_backup` with its date.

#### Scenario: Fresh user, no repository
- **WHEN** onboarding runs and `~/.claude/scout/` is in no repository
- **THEN** the backup question offers creating a private repository or no backup

#### Scenario: State inside the user's config repository
- **WHEN** `~/.claude/scout/` lies inside the repository at `~/.claude`
- **THEN** the question offers using that repository, says it is shared with other files so pushes stay ask-first, or no backup

### Requirement: Existing installs are asked once
An install whose `profile.json` exists but has no `state_backup` SHALL be asked the backup question once,
at the next foreground command. If its state is already inside a repository, it SHALL instead be told
once that the repository is used and how to opt out, and `use this repository` SHALL be recorded.

#### Scenario: Upgraded user without a repository
- **WHEN** a 0.1.0 user's first foreground command runs after upgrading and their state is in no repository
- **THEN** the backup question is asked once and the answer recorded, and it is not asked again
