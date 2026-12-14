# Spec Delta

## ADDED Requirements

### Requirement: Auto-push switch
The plugin SHALL declare a boolean `userConfig` option allowing auto-push of the state repository,
effective as off when unset. Its description SHALL say that it applies only to a private repository
holding nothing but scout state. After a repository is created at onboarding, Claude SHALL tell the user
where to turn it on.

#### Scenario: After creating the repository
- **WHEN** the backup step created `scout-state`
- **THEN** the user is told that pushes are asked for, and that auto-push can be turned on in the plugin's settings dialog
