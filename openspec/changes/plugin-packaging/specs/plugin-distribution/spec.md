# Spec Delta

## Purpose

Defines how scout is packaged and distributed as a Claude Code plugin: the marketplace it installs from,
how releases are versioned, and what may reach a user's plugin cache.

## ADDED Requirements

### Requirement: Installable from the repository's own marketplace
The repository SHALL publish a marketplace that lists one plugin named `scout`, sourced from the
`plugins/scout/` subdirectory. A user SHALL be able to install it with two commands and no edits to any
settings file.

#### Scenario: Two-command install
- **WHEN** a user runs `/plugin marketplace add DukeOfErl/claude-scout` and then `/plugin install scout@<marketplace-name>`
- **THEN** the plugin is installed and its commands and hooks are active in the next session without the user editing `settings.json`

### Requirement: Shipped content excludes developer material
The plugin directory SHALL contain only what runs at the user's end: manifest, skills, shared policy,
hook configuration, hook scripts, README and license. Project `CLAUDE.md`, `docs/`, ADRs, OpenSpec
material, tests and fixtures SHALL stay outside it.

#### Scenario: Plugin cache after install
- **WHEN** the plugin is installed from the marketplace
- **THEN** the installed copy contains no `CLAUDE.md`, `openspec/`, `docs/`, `tests/` or fixture files

### Requirement: Explicit release version
The plugin manifest SHALL declare a `version`. A release SHALL change this version. A commit that leaves
the version unchanged SHALL NOT be offered to users as an update.

#### Scenario: Version declared
- **WHEN** the manifest is read
- **THEN** it carries a semantic version, `0.2.0` for the first plugin release

### Requirement: Strict validation passes
The plugin and the marketplace SHALL pass `claude plugin validate --strict` with no errors and no
warnings.

#### Scenario: Validation gate
- **WHEN** `claude plugin validate --strict` runs on the marketplace and on the plugin directory
- **THEN** it exits successfully and reports no warnings

### Requirement: Reserved-name compliance
The plugin's name SHALL be `scout` and SHALL NOT start with `claude-`. The repository name may stay
`claude-scout`.

#### Scenario: Name check
- **WHEN** the manifest's `name` is read
- **THEN** it is `scout`, and the commands are namespaced `/scout:<command>`

### Requirement: Fresh install works in an empty configuration
The plugin SHALL work after a fresh install into an empty Claude Code configuration directory. Its
commands SHALL be listed, its hooks SHALL fire, and it SHALL depend on no file the user is expected to
place by hand.

#### Scenario: Empty config directory
- **WHEN** the plugin is installed into a new, empty configuration directory and a session starts
- **THEN** `/scout:suggest`, `/scout:refresh` and `/scout:status` are available, and the SessionStart hook runs without error

### Requirement: Updates are reviewed, not automatic
The README SHALL state that hook code runs with the user's full permissions, and that updates arrive
only when the user updates the marketplace. Third-party marketplaces do not auto-update by default, and
the README SHALL NOT tell users to turn auto-update on.

#### Scenario: README on updates
- **WHEN** a user reads the README's install section
- **THEN** it says how to update and that hook scripts run outside the sandbox with the user's permissions
