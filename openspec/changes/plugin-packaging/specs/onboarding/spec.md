# Spec Delta

## Purpose

Defines the first-run setup that collects what a plugin setting cannot hold: what the user is tracking
for, and which sources feed the digest.

## ADDED Requirements

### Requirement: Onboarding runs once, on the first command without a profile
When `profile.json` does not exist, the first scout command SHALL create it from the shipped defaults.
Before doing anything else, it SHALL then run onboarding. Onboarding SHALL NOT run when `profile.json`
exists.

#### Scenario: First run
- **WHEN** a user runs any scout command and `profile.json` is absent
- **THEN** onboarding runs once, `profile.json` is written, and the command then continues

#### Scenario: Existing profile
- **WHEN** `profile.json` exists
- **THEN** no onboarding question is asked

### Requirement: Onboarding questions in one dialog
Onboarding SHALL ask, in one dialog, for learning goals (multi-select, 1–3, free text allowed) and for
sources (use defaults, or make changes). It SHALL NOT ask for the suggestion cadence, which is a plugin
setting.

#### Scenario: Questions asked
- **WHEN** onboarding runs
- **THEN** the dialog holds exactly the learning-goals and sources questions, and states that the suggestion cadence is in `/config`

### Requirement: Learning goals recorded verbatim
Chosen learning goals, including free-text answers, SHALL be stored verbatim in
`profile.json.user.learning_goals`.

#### Scenario: Free-text goal
- **WHEN** the user picks "Other" and types a goal
- **THEN** that exact text is stored as a learning goal

### Requirement: Added sources pass a fitness check
A source added at onboarding SHALL be given a role (discovery, corroboration or calibration). A
single-voice or launch-hype feed SHALL NOT enter the discovery role.

#### Scenario: Vendor blog proposed as discovery
- **WHEN** the user adds a single vendor's blog as a source
- **THEN** it is recorded as corroboration or refused for discovery, with the reason given
