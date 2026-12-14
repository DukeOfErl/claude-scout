# claude-scout: notes for coding agents

## What this is

The source of the **scout** Claude Code plugin. Scout tracks curated GenAI sources, keeps a
traction-gated, reviewed digest of tools and concepts, and suggests one item at the right moment. The
shipped plugin is `plugins/scout/`. Everything else in this repository is developer material and is
never loaded by users.

## Architecture

- `.claude-plugin/marketplace.json`: the repo's own marketplace (one plugin, source `./plugins/scout`).
- `plugins/scout/policy.md`: the single policy (gate, review, scoring, suggestion rules, onboarding,
  push rules). Each skill inlines it at invocation through `scripts/show-policy` under an exact Bash rule
  (ADR 0010, design D9).
- `plugins/scout/skills/{suggest,refresh,status}`: thin skills with exact `allowed-tools`. `refresh`
  forks into the `scout:refresher` agent; `suggest` and `status` read state only through
  `scout:reader`.
- `plugins/scout/hooks/`: stdlib Python, exec-form commands.
  - `session_start.py`: due notices, warnings within a three-line budget, project context without git.
  - `validate_json.py`: PostToolUse JSON check.
  - `approve_skill.py`: approves exactly `scout:refresh`, `scout:suggest` and `scout:status`.
  - `on_stop.py`: the single end-of-turn entry point; commits state (`scout_hooks/commit.py`).
  - `scout_hooks/`: shared paths, safe IO, the locked hook record, rendering, settings, git-config
    allowlist, secret patterns.
- State is in `~/.scout/` (`SCOUT_STATE_DIR` for tests). Hooks write only `${CLAUDE_PLUGIN_DATA}` and a
  read-only mirror in `~/.cache/scout/`.
- Diagrams: `docs/diagrams/architecture.md`. Decisions: `docs/decisions/`. Behavioural spec:
  `openspec/specs/` (and in-flight changes under `openspec/changes/`).

## Working here

- Tests: `python3 -m unittest discover -s tests -t .` (stdlib only, no network). Fixtures must be
  synthetic: `tests/test_fixtures_synthetic.py` enforces it.
- Validate both the marketplace and the plugin: `claude plugin validate --strict .` and
  `claude plugin validate --strict plugins/scout`. The first checks only the marketplace file.
- Installed copies are cached by `version`: bump it in `plugin.json` for every change users should get.
- Try the plugin: `claude --plugin-dir plugins/scout`, optionally with `SCOUT_STATE_DIR=<scratch dir>`.
  **Never** add this checkout as a marketplace for daily use: a local-path marketplace loads in place and
  would run a dev branch's hooks in every session (ADR 0020).
- Hooks run outside the sandbox with the user's permissions. Any change to `scout_hooks/commit.py`,
  `gitconfig.py` or `safeio.py` gets tests first and a fault-seeding pass.
- Platform facts change between Claude Code releases. Check `docs/decisions/0010-platform-facts-verified.md`
  before relying on one, and re-probe when the minimum version moves.
