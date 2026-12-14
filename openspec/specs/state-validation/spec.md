# state-validation Specification

## Purpose

Catches a malformed scout state file the moment Claude writes it, and sends the error back to Claude so
it repairs the file in the same turn, without a validation command or a permission rule.

## Requirements

### Requirement: JSON state files are validated on every write
After every file-editing tool call whose target is a `.json` file inside the scout state directory, a
hook SHALL parse the file. If parsing fails, it SHALL return the error (file, line, column, message) to
Claude, so Claude repairs it in the same turn.

#### Scenario: Broken write caught
- **WHEN** Claude writes `~/.scout/state.json` with a trailing comma
- **THEN** Claude receives an error naming the file and the position of the fault, and can repair it in the same turn

#### Scenario: Valid write
- **WHEN** Claude writes a well-formed `profile.json`
- **THEN** the hook produces no output

### Requirement: Only scout's state is checked
The hook SHALL ignore writes outside the scout state directory and non-JSON files inside it. It SHALL
compare resolved real paths, so a path given relatively, through a symlink or with `..` is judged by
where it lands. It SHALL read only regular files.

#### Scenario: JSON elsewhere
- **WHEN** Claude writes a broken `package.json` in a project
- **THEN** the hook stays silent and exits 0

#### Scenario: Path that escapes by ..
- **WHEN** Claude writes `~/.scout/../.claude/settings.json`
- **THEN** the hook treats it as outside the state directory

### Requirement: Validation needs no permission rule
Validation SHALL NOT require any allow rule, Bash permission or script the user places by hand.

#### Scenario: Fresh install
- **WHEN** the plugin is freshly installed and a state file is written with a syntax error
- **THEN** the error is caught without the user having added anything to `settings.json`
