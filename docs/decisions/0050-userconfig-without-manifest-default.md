# 0050. Hold the cadence in `userConfig`, with no manifest default

- **Status:** accepted
- **Date:** 2026-12-09
- **Pull request:** (plugin-packaging)

## Context

`userConfig` is the documented plugin mechanism for per-user settings. Its values are prompted at
install, editable in the plugin's settings, and exported to hooks as `CLAUDE_PLUGIN_OPTION_<KEY>`
(ADR 0010). The variable is exported for every option. A manifest `default` would therefore reach
hooks as if the user had chosen it, and it would silently override a 0.1.0 user's
`profile.json.user.min_days_between_suggestions` (the maintainer's was 3).

## Decision

- `min_days_between_suggestions` is a number option with `min: 1` and **no** `default`.
- Readers apply this precedence: a valid setting, then the profile key, then 7 in code.
- While the setting is unset and the profile has a value, the user is told once a day to set it. While
  both exist and differ, the user is told, and the profile key stays until they match.
- Options added by later updates are announced once at session start, because the settings dialog does
  not appear on update.

## Trade-off

The setting dialog shows an empty field rather than 7, so its description says "Leave empty for 7".
