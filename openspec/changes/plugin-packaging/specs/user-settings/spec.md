# Spec Delta

## Purpose

Defines the per-user settings a user can see and change through Claude Code's plugin configuration,
rather than by editing scout's state files, and how existing values move there.

## ADDED Requirements

### Requirement: Minimum days between suggestions is a plugin setting
The plugin SHALL declare a `userConfig` option for the minimum number of days between unprompted
suggestions. It SHALL default to 7, be prompted at install, and be editable in `/config`. Hooks SHALL
read it from the environment Claude Code passes them. Skills SHALL be given the same value.

#### Scenario: Install prompt
- **WHEN** a user installs the plugin
- **THEN** they are asked for the minimum days between suggestions, with 7 offered as the default

#### Scenario: Changed in /config
- **WHEN** the user changes the value in `/config`
- **THEN** the next session's suggestion-due check and the suggest command both use the new value

### Requirement: Invalid values fall back safely
An absent, non-numeric, zero or negative value SHALL be treated as the default of 7 by every reader.
Each reader SHALL say once, in its output, that it used the default.

#### Scenario: Non-numeric value
- **WHEN** the setting holds `"weekly"`
- **THEN** the suggestion-due check uses 7 and its context line notes the fallback

### Requirement: One-time migration from profile.json
When `userConfig` holds no value and `profile.json.user.min_days_between_suggestions` exists, scout SHALL
use the old value, tell the user once how to set it in `/config`, and remove the key from `profile.json`
only after the user has set the setting.

#### Scenario: Maintainer's install with value 3
- **WHEN** `profile.json` holds `min_days_between_suggestions: 3` and the plugin setting is unset
- **THEN** the suggestion-due check uses 3, and the next foreground command tells the user to set it in `/config`

#### Scenario: After the user sets it
- **WHEN** the plugin setting is set and `profile.json` still holds the old key
- **THEN** the plugin setting wins, and the next command that writes `profile.json` drops the old key

### Requirement: profile.json keeps only what settings cannot express
`profile.json` SHALL hold sources with their roles, learning goals and the project profile, and SHALL NOT
gain new scalar settings that `userConfig` can hold.

#### Scenario: New scalar setting proposed
- **WHEN** a later change needs an on/off switch or a number set per user
- **THEN** it is added to `userConfig`, not to `profile.json`
