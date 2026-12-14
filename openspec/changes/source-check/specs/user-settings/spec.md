# Spec Delta

## ADDED Requirements

### Requirement: Feed fetching switch
The plugin SHALL declare a boolean `userConfig` option for background feed fetching, effective as on when
unset, and described as fetching the configured sources once a day. Users upgrading to the version that
adds it SHALL be told once, by the new-option announcement.

#### Scenario: Turned off
- **WHEN** the user sets feed fetching off in the plugin's settings dialog
- **THEN** from the next session no hook fetches, and the refresh fetches through WebFetch

#### Scenario: Upgrader
- **WHEN** a user updates to the version that adds the switch
- **THEN** the next startup tells them once that fetching is on and where to turn it off

### Requirement: Extra feed hosts setting
The plugin SHALL declare a string `userConfig` option: a comma-separated list of extra hostnames the
fetch hook may contact, empty by default. Entries that are not plain hostnames SHALL be ignored and
reported once.

#### Scenario: Host with a path
- **WHEN** the setting holds `example.org/feed, news.example.com`
- **THEN** only `news.example.com` is approved, and the user is told `example.org/feed` is not a hostname
