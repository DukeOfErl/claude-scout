# Proposal

## Why

Scout is a single-file user skill. Installing it takes a clone, two copied scripts and hand edits to
`settings.json` (a SessionStart hook, nine allow rules, a sandbox `allowWrite`). The parts that have to
happen reliably are left to the model, and they fail without any sign. On 2026-12-02 a refresh changed
all three state files, did not commit them and did not set `uncommitted_since`. Packaging scout as a
Claude Code plugin lets hooks take over the mechanical work, and lets users install it without editing
their own configuration. Work package 1 of `docs/plugin-release-brief.md`; release 0.2.0 needs it.

## What Changes

- **BREAKING** Scout ships as a plugin named `scout` from this repo's own marketplace
  (`.claude-plugin/marketplace.json`, entry source `./plugins/scout`). The shipped plugin lives in
  `plugins/scout/` and the developer material stays outside it. `plugin.json` sets `version` (0.2.0).
- **BREAKING** `/scout [mode]` becomes three commands: `/scout:suggest`, `/scout:refresh` (today's
  `scout` mode) and `/scout:status`. All three read one shared policy file. The single-file "copy
  SKILL.md" install path is dropped.
- A **SessionStart hook** replaces `scripts/check-due.sh`. It keeps the refresh-due and suggestion-due
  context and the yellow silence warning. It also reports a persistence failure.
- A **PostToolUse hook** on `Write|Edit` validates JSON under the state directory and sends errors back
  to Claude. It replaces `scripts/validate.sh` and its allow rule.
- A **state-commit hook** commits changed state files at the end of each turn and each subagent. It
  replaces the model-run steps in "Persisting state (git)". Hooks run outside the sandbox, so the
  `allowWrite` on the state repo's `.git` is no longer needed. Pushing stays ask-first and is still done
  by the model in a foreground session.
- **`userConfig`** in the manifest holds the minimum number of days between suggestions. It replaces
  `profile.json.user.min_days_between_suggestions`, and the migration reads the old value once.
- **Onboarding shrinks** to learning goals and sources. The cadence question moves to the install
  prompt (`userConfig`).
- **`allowed-tools` frontmatter** on the three skills carries their tool grants. The README's
  allow-rule list goes away.
- The README install section is rewritten to two commands. The maintainer's own install (cloned user
  skill, settings hook, allow rules, sandbox rule) is migrated to the plugin.

## Capabilities

### New Capabilities

- `plugin-distribution`: how scout is packaged, versioned, installed and updated, and what a user's
  plugin cache may contain.
- `scout-commands`: the three user-facing commands, the shared policy they read, and their tool grants.
- `user-settings`: per-user settings held in `userConfig`, and the migration of the settings that move
  out of `profile.json`.
- `onboarding`: the first-run questions for whatever `userConfig` cannot hold.
- `session-start-notice`: what scout tells Claude and the user when a session starts.
- `state-validation`: automatic JSON validation of scout's state files when Claude writes them.
- `state-persistence`: committing scout state to the user's own repository, recording failures, and the
  rules for pushing.

### Modified Capabilities

None. `openspec/specs/` is empty: no capability has been specified yet.

## Impact

- New: `plugins/scout/` (manifest, three skills, shared policy, `hooks/hooks.json`, hook scripts),
  `.claude-plugin/marketplace.json`, `tests/` (stdlib `unittest`, recorded fixtures), and a headless
  `allowed-tools` probe kept as a manually run regression test.
- Removed: repo-root `SKILL.md`, `scripts/check-due.sh` and `scripts/validate.sh`. Their content moves
  into the plugin.
- Docs: README install and usage, CHANGELOG, ADRs for the packaging decisions, a project `CLAUDE.md`
  at the repo root (developer-only, never shipped), and an architecture diagram.
- User state in `~/.claude/scout/` keeps its format. Changes: the cadence key moves to `userConfig`,
  and the commit failure flag moves from `state.json.uncommitted_since` into a file only the hooks
  write.
- Users must reinstall. The `/scout` command name changes, and the hook and allow rules from 0.1.0 must
  be removed from `settings.json` by hand. The README gives these steps.
- Depends on Claude Code features verified on 2.1.339 (see the brief's Verified section); the
  version is recorded in the README as the minimum tested.
