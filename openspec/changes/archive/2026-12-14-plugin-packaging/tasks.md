# Tasks

Branch: `feat/plugin-packaging` off `main` after `plan/plugin-release` is merged. Design: design.md.
Every platform check records the date, `claude --version` and the command or docs page in ADR 0010.

## 1. Confirm platform facts the design relies on (throwaway plugin via `--plugin-dir`)

- [x] 1.1 Read the current plugins-reference, hooks, skills, permissions and permission-modes docs, and confirm design Context line by line. Verify: ADR 0010 lists each fact with page, date and version, and any difference is fixed in design.md before coding.
- [x] 1.2 Exact grants: a probe skill with `Edit(~/.scout/state.json)` writes it without a prompt in default mode, and a write to `~/.scout/.git/config` from the same skill prompts. Verify: both outcomes are recorded. If the first prompts, stop and revisit D2 with the maintainer.
- [x] 1.3 Model-invoked approval: probe a plugin `PreToolUse` hook on `Skill` that allows only `scout:refresh`/`scout:suggest`. Verify: a model-invoked `scout:refresh` runs without a prompt, a model-invoked other skill still prompts, and a control run without the hook prompts. Adopt per D9 only if all three hold.
- [x] 1.4 Forks: `context: fork` + `background: true` runs without blocking the foreground interactively, `SubagentStop` reports `agent_type` `scout:refresher`, and a `systemMessage` from `SubagentStop` is shown to the user. Verify: each observed in a live session and recorded.

## 2. Scaffold

- [x] 2.1 Create the marketplace and `plugin.json` (name `scout`, version `0.2.0-alpha.1`, `userConfig.min_days_between_suggestions` with no default), `LICENSE`, and a user README in `plugins/scout/`. Verify: `claude plugin validate --strict` passes on both. If the pre-release version is rejected, use `0.2.0` and update the plugin-distribution scenario.
- [x] 2.2 Add `tests/` with a stdlib `unittest` runner and a synthetic-fixtures folder. Add a test that fails if any fixture lacks `"synthetic": true` or contains a path under the maintainer's home. Verify: the runner exits 0. Then a deliberately failing test and an unmarked fixture each make it exit non-zero.

## 3. Policy and skills (a port: review as new text)

- [x] 3.1 Move the body of `SKILL.md` into `plugins/scout/policy.md` and review it as new text. Changes:
  - remove persist steps 1–6, `validate.sh` and `uncommitted_since`;
  - the state path becomes `~/.scout/`;
  - the cadence comes from D8, and the profile key is dropped only when equal;
  - add the rules "announce a model-invoked command in one sentence; no retry after a refusal" and "no refresh while `state.json` does not parse".

  Verify: grep finds no `~/.claude/scout`, `validate.sh`, `check-due.sh` or `~/.claude/skills/scout`, and the review findings are listed in the PR.
- [x] 3.2 Onboarding in the policy: `/scout:suggest` only, two questions, the settings dialog named for the cadence, ending with the first refresh and expectations. Refresh and status without a profile answer the fixed line. Verify: the onboarding spec's scenarios are walked through against the text and noted in the PR.
- [x] 3.3 Write the three SKILL.md files and the `refresher`/`reader` agents per D9, with exact grants per D2. Verify: `claude plugin validate --strict` passes, and the plugin-dev `skill-reviewer` agent's findings are addressed.

## 4. SessionStart hook (port of `check-due.sh`, reviewed as new code)

- [x] 4.1 Write tests first, from the session-start-notice spec and not from `check-due.sh` output, on synthetic state dirs. Cover:
  - startup only;
  - the grammar, with colour stripped;
  - control characters stripped;
  - the budget with five notices;
  - once per day;
  - the setup hint;
  - refresh-due and suggestion-due context with exact numbers;
  - active-day silence (absence → no warning; 7 active days → the exact line);
  - persistence line with action;
  - unparsable and FIFO `state.json`;
  - leftover hook and skill;
  - project context in a linked worktree with no git process (assert with a `PATH` lacking git);
  - settings precedence, including the mismatch notice and `"weekly"`.

  Verify: the tests fail against an empty stub.
- [x] 4.2 Implement `scout_hooks` (D3, D6, D7, D8) and `session_start.py`, with the `startup` matcher in `hooks.json`. Verify: 4.1 passes, and the timing test on a 600 KB synthetic `state.json` stays under 300 ms.

## 5. JSON validation hook

- [x] 5.1 Write tests: broken JSON in the state dir → exit 2 with file:line:col; valid → silent; JSON elsewhere → silent; a `..` escape → silent; a symlink into the state dir → checked; non-JSON → silent; FIFO → skipped without blocking. Verify: the tests fail against a stub.
- [x] 5.2 Implement `validate_json.py` on `PostToolUse` for the file-editing tools. Verify: 5.1 passes. Under `--plugin-dir` with `SCOUT_STATE_DIR` set to scratch, a deliberately broken write is reported back to Claude and repaired.

## 6. Commit hook

- [x] 6.1 Write tests with temp repos and synthetic state. Cover:
  - no repo, or only an enclosing repo → nothing;
  - a restored clone → commits;
  - one commit per change, exactly the three files by path, a user-staged file untouched;
  - gitfile, `commondir`, and each disallowed config key (`core.fsmonitor`, `include.path`, `remote.origin.pushurl`, `url.x.insteadOf`) → refuse and record with the key, and no git process runs (assert via a fake `git` on `PATH` that records calls);
  - `GIT_DIR` set in the environment → still commits only to the state repo;
  - a secret pattern in `digest.md` → refuse, recording the pattern name but not the text;
  - each in-progress operation before a detached HEAD;
  - invalid JSON for one turn → not recorded, for two → recorded;
  - `index.lock` → recorded with its action, lock untouched;
  - success clears the record;
  - git missing → exit 0;
  - commit-message kinds;
  - two concurrent invocations → one commit;
  - no output ever carries `decision` or `additionalContext`.

  Verify: the tests fail against a stub.
- [x] 6.2 Implement `on_stop.py` and the commit module (D4, D5) on `Stop` and `SubagentStop`. Verify: 6.1 passes.
- [x] 6.3 Seed faults into a **copy** with the `fault-seeding` skill:
  - walk parent directories for the repo;
  - skip the config allowlist;
  - keep `GIT_DIR`;
  - drop the pathspec on `commit`;
  - swap the operation and detached-HEAD order;
  - skip the secret scan.

  Verify: each mutant is caught by exactly its intended test, and survivors are listed in the PR.

## 7. Documentation

- [x] 7.1 README (repo and plugin). Cover:
  - install (both forms, in-session so the settings dialog appears) and how to reopen settings;
  - platforms and `python3`;
  - what hooks do and that they run with the user's permissions;
  - "don't add `~/.scout` allow rules";
  - the one approval if 1.3 is not adopted;
  - that the marketplace clone holds the whole repo;
  - that state is not committed until a repo exists at `~/.scout/`;
  - an upgrade-from-0.1.0 section (remove the hook, allow rules and clone; edit the global CLAUDE.md; move the state; the `/scout` → `/scout:*` mapping).

  Verify: each command runs as written in a scratch config dir.
- [x] 7.2 Add ADRs 0000 (template), 0010 (platform facts, from task 1), 0020 (layout and marketplace), 0030 (state in `~/.scout`, exact grants), 0040 (hook commits: the repository rule, the checks, the isolated git), and 0050 (`userConfig` without a manifest default). Verify: each claim names its command, version and date, and no ADR names a personal remote or sandbox rule.
- [x] 7.3 Add `docs/diagrams/architecture.md` (generated where possible), a root `CLAUDE.md` (architecture, the `--plugin-dir` dev loop, the test command, and "never install the dev checkout as a marketplace") and `docs/REQUIREMENTS.md` as a pointer to `openspec/specs/`. Verify: the diagrams render on GitHub, and none of these files sit under `plugins/scout/`.
- [x] 7.4 Update `CHANGELOG.md` `[Unreleased]` with entries for every proposal bullet, BREAKING marked. Remove repo-root `SKILL.md` and `scripts/`. Verify: `git grep` finds `check-due`, `validate.sh` and `~/.claude/scout` only in CHANGELOG history and the upgrade section.

## 8. Integration checks

- [x] 8.1 Fresh install from the pushed branch's GitHub marketplace into an empty `CLAUDE_CONFIG_DIR`, with `SCOUT_STATE_DIR` set to scratch. Verify:
  - the three commands are listed;
  - the setup hint shows once;
  - `/scout:suggest` onboards and starts a refresh;
  - no file outside the two directories changed;
  - the plugin cache holds no `CLAUDE.md`, `docs/`, `openspec/` or `tests/`.
- [x] 8.2 Commit the brief's `allowed-tools` probe as `tests/probes/allowed_tools_probe.sh`, a manual run that is not part of the unit suite. It includes the control skill that must be denied and the exact-`Edit` case from 1.2. Verify: it reproduces the recorded results on 2.1.339, and it aborts if the control case is allowed.
- [x] 8.3 Run the plugin-dev `plugin-validator` agent. Verify: its findings are fixed or answered in the PR.

## 9. Migrate the maintainer's install (each settings edit shown and approved first)

- [x] 9.1 Remove the 0.1.0 pieces: the settings hook entry and the scout allow rules (`validate.sh` ×2, `Read`/`Edit(~/.claude/scout/**)`). Ask about the source `WebFetch` and `WebSearch` rules. Remove the clone if clean, and rewrite the global CLAUDE.md Scout section. Verify: the next session shows no leftover warning, and `/scout` does not resolve.
- [x] 9.2 Move the state to `~/.scout/`, validate it, and remove `scout/` from the config repository in a commit there. Verify: the three files parse in `~/.scout/`, and `git -C ~/.claude ls-files scout` is empty.
- [x] 9.3 Install from the GitHub marketplace in-session and set the cadence to 3. Verify: the SessionStart context reports cap 3 from the plugin setting, and the mismatch notice does not appear.

Migration done 2026-12-14. The plugin was installed from the shell
(`claude plugin install scout@claude-scout --config min_days_between_suggestions=3`), not in-session: the flag
sets the option without the dialog. `~/.scout` is a private `scout-state` repository. A headless
`/scout:status` against the real state produced the report, and the hooks ran: the record was written, and
the commit hook passed its repository checks with `ahead` 0.

## Workflow follow-up

- Three review agents (security, core assumptions, user experience) plus `/code-review` before merge.
- Archive after merge, then propose a retro.
