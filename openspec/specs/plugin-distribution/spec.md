# plugin-distribution Specification

## Purpose

Defines how scout is packaged and distributed as a Claude Code plugin: the marketplace it installs from,
how releases are versioned, which platforms it supports, and what may reach a user's plugin cache.

## Requirements

### Requirement: Installable from the repository's own marketplace
The repository SHALL publish a marketplace listing one plugin named `scout`, sourced from the
`plugins/scout/` subdirectory. A user SHALL be able to install it in one or two commands, without
editing any settings file.

#### Scenario: Install from GitHub
- **WHEN** a user runs `/plugin marketplace add DukeOfErl/claude-scout` and `/plugin install scout@<marketplace-name>`, or the one-step `/plugin install scout --marketplace DukeOfErl/claude-scout`
- **THEN** the plugin is installed, and its commands and hooks are active in the next session, without the user editing `settings.json`

### Requirement: Loaded plugin excludes developer material
The plugin directory SHALL contain only what runs at the user's end: the manifest, skills, agents, the
shared policy, hook configuration, hook scripts, README and license. Project `CLAUDE.md`, `docs/`, ADRs,
OpenSpec material, tests and fixtures SHALL stay outside it. The README SHALL say that the marketplace
clone holds the whole repository, and that only `plugins/scout/` is loaded.

#### Scenario: Plugin cache after install
- **WHEN** the plugin is installed from the GitHub marketplace
- **THEN** its copy in the plugin cache contains no `CLAUDE.md`, `openspec/`, `docs/`, `tests/` or fixture files

### Requirement: Explicit versions
The manifest SHALL declare a `version`. Each merged work package before the release SHALL carry a
pre-release version `0.2.0-alpha.N`. The release SHALL be `0.2.0`. A commit that leaves the version
unchanged SHALL NOT be offered to users as an update.

#### Scenario: Version after the first merged package
- **WHEN** the manifest is read on `main` after `plugin-packaging` is merged
- **THEN** it carries `0.2.0-alpha.1`, or `0.2.0` if `claude plugin validate --strict` rejects pre-release versions, in which case the work packages are released together

### Requirement: Strict validation passes
The plugin and the marketplace SHALL pass `claude plugin validate --strict` with no errors and no
warnings.

#### Scenario: Validation gate
- **WHEN** `claude plugin validate --strict` runs on the marketplace and on the plugin directory
- **THEN** it exits successfully and reports no warnings

### Requirement: Reserved-name compliance
The plugin's name SHALL be `scout`, never a name starting with `claude-`. The repository name may stay
`claude-scout`.

#### Scenario: Name check
- **WHEN** the manifest's `name` is read
- **THEN** it is `scout`, and the commands are namespaced `/scout:<command>`

### Requirement: Fresh install works in an empty configuration
The plugin SHALL work after a fresh install into an empty Claude Code configuration directory. Its
commands SHALL be listed, its hooks SHALL fire, and it SHALL depend on no file the user is expected to
place by hand.

#### Scenario: Empty config directory and scratch state
- **WHEN** the plugin is installed into a new, empty configuration directory, with `SCOUT_STATE_DIR` pointing to an empty scratch directory, and a session starts
- **THEN** `/scout:suggest`, `/scout:refresh` and `/scout:status` are available, the SessionStart hook runs without error, and no file outside those two directories changes

### Requirement: Supported platforms are stated
The README and the plugin description SHALL state the supported platforms (Linux, macOS, WSL) and that
`python3` must be on `PATH`. Native Windows SHALL be stated as unsupported.

#### Scenario: README on requirements
- **WHEN** a user reads the README's install section
- **THEN** it names the supported platforms, the `python3` requirement and the minimum tested Claude Code version

### Requirement: Updates and hook power are explained
The README SHALL state four things: hook scripts run outside the sandbox with the user's permissions;
updates arrive only when the user updates the marketplace; how to reopen the plugin's settings dialog;
and that third-party marketplaces do not auto-update by default. It SHALL NOT tell users to turn
auto-update on.

#### Scenario: README on updates
- **WHEN** a user reads the README's install section
- **THEN** it says how to update and how to change settings, and that hooks run with the user's permissions
