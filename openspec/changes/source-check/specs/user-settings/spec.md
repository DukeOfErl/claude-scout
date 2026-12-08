# Spec Delta

## ADDED Requirements

### Requirement: Feed fetching switch
The plugin SHALL declare a boolean `userConfig` option that turns background feed fetching on or off,
defaulting to on, and described at install as fetching the configured sources once a day.

#### Scenario: Turned off in /config
- **WHEN** the user sets feed fetching off
- **THEN** from the next session no hook fetches, and the refresh fetches through WebFetch

### Requirement: Extra feed hosts setting
The plugin SHALL declare a string `userConfig` option holding a comma-separated list of extra hostnames
the fetch hook may contact, defaulting to empty. Entries that are not plain hostnames SHALL be ignored
and reported once.

#### Scenario: Host with a path
- **WHEN** the setting holds `example.org/feed, news.example.com`
- **THEN** only `news.example.com` is approved, and the user is told `example.org/feed` is not a hostname
