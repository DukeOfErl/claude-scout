# user-settings Specification

## Purpose

Defines the per-user settings a user can see and change through Claude Code's plugin configuration,
rather than by editing scout's state files, and how existing values move there.

## Requirements

### Requirement: Minimum days between suggestions is a plugin setting
The plugin SHALL declare a `userConfig` number option for the minimum days between unprompted
suggestions, editable in the plugin's settings dialog. The manifest SHALL NOT give it a default. Scout
SHALL apply 7 in code when it is unset, so that an unset value can be told from a chosen one.

#### Scenario: Changed in the settings dialog
- **WHEN** the user sets the value to 3
- **THEN** the next session's suggestion-due check and the suggest command both use 3

### Requirement: Invalid values fall back safely
An absent, non-numeric, zero or negative value SHALL be treated as 7 by every reader. Each reader SHALL
note that it used the fallback.

#### Scenario: Non-numeric value
- **WHEN** the setting holds `"weekly"`
- **THEN** the suggestion-due check uses 7 and its context line notes the fallback

### Requirement: Migration from profile.json keeps the user's value
Scout SHALL apply this precedence: a valid plugin setting first, then
`profile.json.user.min_days_between_suggestions`, then 7. While both exist and differ, the user SHALL be
told once per day. The profile key SHALL be removed only once both hold the same value.

#### Scenario: Old value 3, setting unset
- **WHEN** `profile.json` holds 3 and the plugin setting is unset
- **THEN** scout uses 3, and tells the user to set 3 in the plugin's settings dialog

#### Scenario: Setting and profile disagree
- **WHEN** the plugin setting is 7 and `profile.json` holds 3
- **THEN** scout uses 7, tells the user that the two differ, and keeps the profile key

### Requirement: New options are announced once
When an update adds a plugin option, the next session start SHALL tell the user once what the option
does, its effective value, and where to change it.

#### Scenario: Update adds an option
- **WHEN** a session starts after an update that added an option the user has never seen
- **THEN** one line names the option, its effective value and the settings dialog, and it does not repeat

### Requirement: profile.json keeps only what settings cannot express
`profile.json` SHALL hold sources with their roles, learning goals and the project profile. A new scalar
setting SHALL go into `userConfig`, not into `profile.json`.

#### Scenario: New scalar setting proposed
- **WHEN** a later change needs an on/off switch or a number set per user
- **THEN** it is added to `userConfig`
