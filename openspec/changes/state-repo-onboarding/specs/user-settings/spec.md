# Spec Delta

## ADDED Requirements

### Requirement: Auto-push switch
The plugin SHALL declare a boolean `userConfig` option that allows auto-push for a dedicated state
repository. It SHALL default to off, and its description SHALL say that it only applies to a repository
holding nothing but scout state, with a private remote.

#### Scenario: Default
- **WHEN** a user installs the plugin and accepts the defaults
- **THEN** auto-push is off
