# 0030. Keep state in `~/.scout/` and grant writes by exact file

- **Status:** accepted (reverses the brief's "state stays in `~/.claude/scout/`")
- **Date:** 2026-12-09
- **Pull request:** (plugin-packaging)

## Context

`~/.claude/` is a protected path. File-tool writes there prompt in default mode and go to the
classifier in auto mode, whatever the allow rules or a skill's `allowed-tools` say (permission-modes
docs, ADR 0010). A refresh writes two or three state files every day, so a default-mode user would be
asked several times a day, partly from a background fork. Probe on 2.1.340: an exact
`Edit(~/.scout-probe/state.json)` grant in `allowed-tools` writes outside the working directory with no
prompt. Within the same directory, a write to `.git/config` (protected) and a write to an ungranted file
are both denied.

## Decision

- State lives in `~/.scout/`.
- Each skill's `allowed-tools` names the state files it writes with exact `Edit(~/.scout/<file>)` rules,
  plus `Read(~/.scout/**)` and `Read(~/.cache/scout/**)`. No grant covers `~/.scout/.git`.
- The README tells users not to add `~/.scout` allow rules to their settings, because settings allow
  rules also widen the Bash sandbox's write list.
- `SCOUT_STATE_DIR` overrides the location, for tests only.

## Trade-off

The decision to move the state away from `~/.claude/` was the maintainer's (2026-12-09). Existing state
has to move, and its history stays in whatever repository held it before. A user who sets
`SCOUT_STATE_DIR` gets prompts, because the grants name the default path.
