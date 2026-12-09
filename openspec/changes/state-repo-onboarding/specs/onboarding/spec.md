# Spec Delta

## MODIFIED Requirements

### Requirement: Onboarding questions in one dialog
Onboarding SHALL ask, in one dialog, for learning goals, for sources, and for state backup. Learning
goals are a multi-select of 1–3, with free text allowed. Sources offer the defaults or making changes.
Onboarding SHALL NOT ask for the suggestion cadence, which is a plugin setting.

#### Scenario: Questions asked
- **WHEN** onboarding runs
- **THEN** the dialog holds exactly the learning-goals, sources and backup questions, and names the plugin settings dialog as the place for the cadence

## ADDED Requirements

### Requirement: Backup choices
When `~/.scout/` is not a repository, the backup question SHALL offer "Create a private repo for scout
(`scout-state`)" and "No backup". The create option's description SHALL say where the repository will
live. Without an authenticated `gh`, it SHALL say that history then stays on this disk only.

#### Scenario: Fresh user with gh
- **WHEN** onboarding runs, `~/.scout/` is not a repository, and `gh` is authenticated
- **THEN** the create option names a private GitHub repository `scout-state` under the user's account

#### Scenario: Fresh user without gh
- **WHEN** `gh` is missing or not authenticated
- **THEN** the create option says the history will be local only, on this disk

### Requirement: An existing repository is used without asking
When `~/.scout/` is already the top level of a repository, the backup question SHALL NOT be asked. The
user SHALL be told once that it is used.

#### Scenario: Restored on a new machine
- **WHEN** the user cloned their `scout-state` repository into `~/.scout/` before onboarding
- **THEN** no backup question is asked, and the user is told that the existing repository holds scout's history

### Requirement: Existing installs are asked once
An install that has a `profile.json`, no repository at `~/.scout/` and no recorded backup choice SHALL be
asked the backup question once, at the next foreground command. The answer SHALL be recorded so that it
is not asked again.

#### Scenario: Upgraded user without a repository
- **WHEN** an upgraded user's first foreground command runs and `~/.scout/` is not a repository
- **THEN** the backup question is asked once and the answer is recorded
