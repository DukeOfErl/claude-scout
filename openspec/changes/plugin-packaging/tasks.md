# Tasks

Branch: `feat/plugin-packaging` off `main`, after `plan/plugin-release` is merged. Design: design.md.
Platform facts come from `docs/plugin-release-brief.md` (Claude Code 2.1.339). Each verification below
records the date, the version and the command it was checked with, in ADR 0010.

## 1. Close the platform unknowns (throwaway plugin via `--plugin-dir`, nothing committed but notes)

- [ ] 1.1 Read the current plugin manifest, skills, hooks and `userConfig` docs on code.claude.com and compare them with the brief. Verify: every difference is recorded in ADR 0010 with the docs date and the installed `claude --version`.
- [ ] 1.2 O1: is `${CLAUDE_PLUGIN_ROOT}` substituted in SKILL.md content? O3: is `${user_config.KEY}`? Verify: a probe skill echoes both, and the result picks the D2/D8 path.
- [ ] 1.3 O2: are `CLAUDE_PLUGIN_DATA` and `CLAUDE_PLUGIN_OPTION_<KEY>` given to hook commands? Check `Stop`/`SubagentStop`/`PostToolUse` stdin fields too. Verify: a probe hook dumps its env and stdin to a scratch file. Record the result, and choose D6's location.
- [ ] 1.4 Interactive `allowed-tools` checks (the brief's Open item): a one-time prompt on a model-invoked Skill call, and whether `Write(~/.claude/scout/**)` scoping works. Verify: a path-scoped write inside is not prompted and a write outside is prompted. Otherwise D9 drops `Write`/`Edit`.
- [ ] 1.5 Does `context: fork` with a `background: true` agent run without blocking the foreground interactively? Verify: type in the foreground while the probe agent sleeps. Record the outcome for D10.

## 2. Scaffold the plugin and marketplace

- [ ] 2.1 Create `.claude-plugin/marketplace.json` (one entry, source `./plugins/scout`) and `plugins/scout/.claude-plugin/plugin.json` (name `scout`, version `0.2.0`, description, author, license, repository, `userConfig.min_days_between_suggestions` number, default 7). Add `LICENSE` and a short user README in `plugins/scout/`. Verify: `claude plugin validate --strict` passes on both with no warnings.
- [ ] 2.2 Add `tests/` with a stdlib `unittest` runner (`python3 -m unittest discover tests`) and a fixtures folder. Verify: the runner exits 0 with one placeholder test, and one deliberately failing test makes it exit non-zero.

## 3. Shared policy and three skills (a port: review it as new text)

- [ ] 3.1 Move the body of `SKILL.md` into `plugins/scout/policy.md`, and review it line by line as new text, not as moved text. Remove what hooks now do (persist steps 1–6, the `validate.sh` instructions, `uncommitted_since`). Keep the push rules and the foreign-material rule. Replace `profile.json` cadence reads with the D8 setting. Add "drop `uncommitted_since` and the old cadence key on the next write". Verify: grep shows no `validate.sh`, `check-due.sh`, `~/.claude/skills/scout` or `uncommitted_since` outside that migration note. Every review finding is fixed or listed in the PR.
- [ ] 3.2 Rewrite onboarding in the policy to the two-question dialog. Its text points to `/config` for the cadence. Verify: the onboarding spec's scenarios are walked through against the text, and the result is noted in the PR.
- [ ] 3.3 Write `skills/suggest`, `skills/refresh` and `skills/status` as thin SKILL.md files: frontmatter with description, `allowed-tools` per D9 (adjusted by 1.4) and `context: fork` + agent for refresh (per 1.5). The body reads the policy through the path chosen in 1.2, then runs the mode-specific steps. Verify: `claude plugin validate --strict` passes, and the plugin-dev `skill-reviewer` agent runs on all three with its findings addressed.
- [ ] 3.4 `status` reads the hook record (D6) for the failure line and the unpushed counts. Verify: with a hand-made record, `/scout:status` under `--plugin-dir` shows both.

## 4. SessionStart hook (port of `check-due.sh`, reviewed as new code)

- [ ] 4.1 Write tests first, from the session-start-notice spec and not from `check-due.sh`'s output, against fixture state directories. Cover: missing dir → silent, refresh due, suggestion due with exact numbers, silence warning, fresh install with nothing eligible, truncated `state.json`, persistence-failure line, leftover 0.1.0 hook, setting precedence including the `"weekly"` fallback, and non-default state dir context. Verify: the tests fail against an empty stub.
- [ ] 4.2 Implement `hooks/session_start.py` and the shared package (state dir per D4, `effective_min_days()` per D8, project path and summary hash per D9). Wire it in `hooks/hooks.json`. Verify: 4.1 passes, and a timing test on a 600 KB synthetic `state.json` finishes in under 300 ms.

## 5. JSON validation hook

- [ ] 5.1 Write tests from the state-validation spec: broken JSON under state dir → exit 2 with file:line:col, valid → silent, outside JSON → silent, `..` escape → silent, symlink into the state dir → checked, non-JSON inside → silent. Verify: the tests fail against a stub.
- [ ] 5.2 Implement `hooks/validate_json.py` (D7) and wire it for `PostToolUse` `Write|Edit`. Verify: 5.1 passes. Under `--plugin-dir`, a deliberate broken write to a scratch state dir (`CLAUDE_CONFIG_DIR` set) is reported back to Claude, which repairs it.

## 6. State-commit hook

- [ ] 6.1 Write tests from the state-persistence spec, using temp git repos: one commit per change, nothing changed → no commit, user's staged file untouched, ignored file never committed, no repo → silent, state dir inside a scout checkout → skip, each in-progress operation reported before detached HEAD, invalid JSON → skip, held `index.lock` → record and lock untouched, success clears the record, git missing → exit 0, commit message kinds (refresh/suggest/update), two concurrent invocations → one commit. Verify: the tests fail against a stub.
- [ ] 6.2 Implement `hooks/commit_state.py` per D5/D6 and wire it for `Stop` and `SubagentStop`. Verify: 6.1 passes, and no code path exits non-zero or emits `decision`.
- [ ] 6.3 Seed faults into a **copy** of `commit_state.py` with the `fault-seeding` skill: drop the explicit pathspec on `commit`, swap the operation and detached-HEAD check order, treat ignored-untracked as eligible, skip the JSON-parse check. Verify: each mutant is caught by exactly the intended test. List survivors in the PR.

## 7. Documentation

- [ ] 7.1 Rewrite the repo README: problems and solution kept, two-command install, `/config` settings, Python 3 requirement, the one expected Skill approval, hooks running with full user access, how updates arrive, an upgrade-from-0.1.0 section (remove the hook, allow rules and sandbox rule, the clone, the scripts; the `/scout` → `/scout:*` mapping). Verify: each install command in it runs as written in a scratch config dir.
- [ ] 7.2 Add `docs/decisions/0000-decision-template.md` and ADRs 0010 (platform facts verified, from task 1), 0020 (plugin layout and marketplace), 0030 (hooks own commits and validation), 0040 (`userConfig` over `profile.json` for scalars). Verify: each names the evidence (command, version, date) behind its claims.
- [ ] 7.3 Add `docs/diagrams/architecture.md` (install; one session's hook timeline as a sequence diagram; commit flow), a root `CLAUDE.md` (architecture for coding agents, dev loop with `--plugin-dir`, the test command), and `docs/REQUIREMENTS.md` as a pointer to `openspec/specs/`. Verify: the diagrams render in GitHub preview, and none of these files appear under `plugins/scout/`.
- [ ] 7.4 Update `CHANGELOG.md` under `[Unreleased]` with Added, Changed, Removed and BREAKING notes. Verify: every proposal bullet has a matching entry.
- [ ] 7.5 Remove repo-root `SKILL.md` and `scripts/`. Verify: `git grep -n "scripts/check-due\|scripts/validate\|copy SKILL.md"` finds only CHANGELOG history.

## 8. Integration checks

- [ ] 8.1 Fresh install into an empty `CLAUDE_CONFIG_DIR`: marketplace add from the local path, install, start a session. Verify: the three commands are listed, the SessionStart hook ran (debug log), no file outside that config dir changed, and no `CLAUDE.md`/`docs/`/`openspec/`/`tests/` sits in its plugin cache.
- [ ] 8.2 Commit the brief's `allowed-tools` probe as `tests/probes/allowed_tools_probe.sh`. It is manual and headless and is not in the unit suite. It includes the control skill that must be denied. Verify: on 2.1.339 it reproduces the brief's table, and it aborts if the control case is allowed.
- [ ] 8.3 Run the plugin-dev `plugin-validator` agent on `plugins/scout`. Verify: its findings are fixed or answered in the PR.

## 9. Migrate the maintainer's install (each settings edit shown and approved first)

- [ ] 9.1 Install from the local marketplace and set the cadence to 3 in `/config`. Verify: the next SessionStart context reports cap 3 from the plugin setting, not from `profile.json`.
- [ ] 9.2 Remove the old SessionStart entry and the scout allow rules from `~/.claude/settings.json`. Ask about the `WebFetch`/`WebSearch` rules and the sandbox write rule, which the backup hooks may share. Verify: the leftover-hook warning stops, and a turn that changes state still commits in `~/.claude`.
- [ ] 9.3 Retire `~/.claude/skills/scout` (only if `git status` is clean) and remove the tracked `scout/check-due.sh` and `scout/validate.sh` from the config repo in a commit there. Verify: `/scout` no longer resolves, and `git -C ~/.claude ls-files scout` lists only the three state files and `profile.json.bak`.

## Workflow follow-up

- Run the three review agents (security, core assumptions, user experience) on the implementation, plus `/code-review`, before merge (see the brief's Reviews section).
- Archive the change after merge, then propose a retro.
