# onboarding Specification

## Purpose

Defines the first-run setup that collects what a plugin setting cannot hold: what the user is tracking
for, and which sources feed the digest.

## Requirements

### Requirement: Onboarding runs in the foreground through the suggest command
When `profile.json` does not exist, `/scout:suggest` SHALL create it from the shipped defaults, then run
onboarding before anything else. `/scout:refresh` and `/scout:status` SHALL NOT onboard. Without a
profile they SHALL answer with one line pointing to `/scout:suggest`.

#### Scenario: First run through suggest
- **WHEN** a user runs `/scout:suggest` and `profile.json` is absent
- **THEN** onboarding runs once, `profile.json` is written, and the command continues

#### Scenario: Refresh before setup
- **WHEN** `/scout:refresh` runs without a profile
- **THEN** it changes nothing and answers `Scout: not set up yet. Run /scout:suggest to set up.`

### Requirement: Onboarding questions in one dialog
Onboarding SHALL ask, in one dialog, for learning goals and for sources. Learning goals are a
multi-select of 1–3, with free text allowed. Sources offer the defaults or making changes. Onboarding
SHALL NOT ask for the suggestion cadence, which is a plugin setting.

#### Scenario: Questions asked
- **WHEN** onboarding runs
- **THEN** the dialog holds exactly the learning-goals and sources questions, and names the plugin settings dialog as the place for the cadence

### Requirement: Learning goals recorded verbatim
Chosen learning goals, including free-text answers, SHALL be stored verbatim in
`profile.json.user.learning_goals`.

#### Scenario: Free-text goal
- **WHEN** the user picks "Other" and types a goal
- **THEN** that exact text is stored as a learning goal

### Requirement: Added sources pass a fitness check
A source added at onboarding SHALL be given a role: discovery, corroboration or calibration. A
single-voice or launch-hype feed SHALL NOT enter the discovery role.

#### Scenario: Vendor blog proposed as discovery
- **WHEN** the user adds a single vendor's blog as a source
- **THEN** it is recorded as corroboration or refused for discovery, with the reason given

### Requirement: Onboarding ends with the first refresh and expectations
Onboarding SHALL end by starting the first refresh. It SHALL tell the user that standard items can
appear after it, and that emerging items need sightings at least 14 days apart.

#### Scenario: End of onboarding
- **WHEN** the onboarding dialog is answered
- **THEN** the first refresh starts, and the user is told when to expect first suggestions
