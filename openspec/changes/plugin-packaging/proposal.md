# Proposal

## Why

Scout is a single-file user skill. Installing it takes a clone, two copied scripts and hand edits to
`settings.json`: a SessionStart hook, nine allow rules and a sandbox `allowWrite`. The parts that have
to happen reliably are left to the model, and they fail without any sign: on 2026-12-02 a refresh
changed all three state files, did not commit them and did not set `uncommitted_since`. Its state lives
in `~/.claude/`, where Claude Code asks before every file write whatever the allow rules say, and
commits go into whichever repository happens to enclose it. Packaging scout as a plugin moves the
mechanical work into hooks, puts the state where grants work, and installs without editing the user's
configuration. Work package 1 of `docs/plugin-release-brief.md`; release 0.2.0 needs it.

## What Changes

- **BREAKING** Scout ships as a plugin named `scout` from this repo's own marketplace
  (`.claude-plugin/marketplace.json`, entry source `./plugins/scout`). Developer material stays outside
  `plugins/scout/`. Merged work packages carry `0.2.0-alpha.N`, and the release is `0.2.0`.
- **BREAKING** `/scout [mode]` becomes `/scout:suggest`, `/scout:refresh` and `/scout:status`, which read
  one shared policy file. The single-file install path is dropped.
- **BREAKING** State moves from `~/.claude/scout/` to **`~/.scout/`**, out of Claude Code's protected
  config directory, so exact `Edit` grants in `allowed-tools` let refresh and suggest write state without
  prompts. Grants name the three state files and never cover `.git`.
- **BREAKING** **State is committed by a hook**, at the end of each turn and each subagent run, and
  **only when `~/.scout/` is itself a repository**: never into an enclosing one. Before running git, the
  hook checks the repository and refuses one with a gitfile, a `commondir` or config keys outside an
  allowlist. Git runs without repository-supplied programs, and secret-like content is refused. Pushing
  stays ask-first, in a foreground command, with a diffstat.
- A **SessionStart hook** replaces `scripts/check-due.sh`. It runs at startup only, uses one message
  grammar and a three-line budget, gives a setup hint before onboarding, counts silence in active days,
  and warns when state is unreadable or uncommitted or when 0.1.0 leftovers remain. It also gives Claude
  the project context without running git.
- A **PostToolUse hook** validates state JSON on write, replacing `scripts/validate.sh` and its allow rule.
- **Onboarding** runs only in the foreground through `/scout:suggest`, asks two questions (learning goals,
  sources), and ends by starting the first refresh.
- **`userConfig`** holds the minimum days between suggestions, with no manifest default and 7 applied in
  code. The value migrates from `profile.json` without being lost.
- **Feed-derived text is read in forks** (refresh, suggestion card, status report), and the main
  conversation receives only their output.
- If the platform allows it, a plugin hook approves the plugin's own two model-invoked commands, and
  nothing else.
- README rewritten for the plugin. The maintainer's install moves to the GitHub marketplace.

## Capabilities

### New Capabilities

- `plugin-distribution`: packaging, versioning, platforms, install and update, and what is loaded.
- `scout-commands`: the three commands, the shared policy, exact grants, model-invoked commands, forks.
- `user-settings`: per-user settings in `userConfig`, and the migration out of `profile.json`.
- `onboarding`: the first-run questions and where onboarding may run.
- `session-start-notice`: what scout tells Claude and the user at session start, and the message rules.
- `state-validation`: JSON validation of state files on write.
- `state-persistence`: when and how state is committed, the repository checks, failure records and
  push rules.

### Modified Capabilities

None. `openspec/specs/` is empty.

## Impact

- New: `plugins/scout/` (manifest, skills, agents, `policy.md`, `hooks/hooks.json`, hook scripts),
  `.claude-plugin/marketplace.json`, and `tests/` with stdlib `unittest` and synthetic fixtures. The
  headless `allowed-tools` probe is kept as a manual regression check.
- Removed: repo-root `SKILL.md`, `scripts/check-due.sh` and `scripts/validate.sh`.
- User state moves to `~/.scout/` in the same format. `state.json.uncommitted_since` is retired, because
  failures are recorded in the plugin data directory. `SCOUT_STATE_DIR` overrides the location, for
  tests only.
- Docs: README, CHANGELOG, ADRs, a developer `CLAUDE.md`, an architecture diagram, and a short revision
  section in the brief.
- Users reinstall. The README's upgrade steps cover the 0.1.0 settings entries, the cloned skill, the
  state move and a global `CLAUDE.md` that names the old skill.
