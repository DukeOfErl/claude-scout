# Design

## Context

See proposal.md (Why) and `docs/plugin-release-brief.md` (Decided, Verified). Current state, observed on
2026-12-08:

- The repo root is the skill: `SKILL.md` (≈20 KB, all policy and all modes), `scripts/check-due.sh` (a
  SessionStart hook: bash that wraps Python), `scripts/validate.sh`. There are no tests.
- The maintainer's install: `~/.claude/skills/scout` is a clone of this repo at `main`. State is in
  `~/.claude/scout/`, inside the maintainer's config repo `~/.claude`. That repo is shared, private and
  whitelist-ignored, and it tracks `scout/{state,digest,profile}.json|md` plus the two copied scripts.
  `settings.json` holds the SessionStart hook entry, nine scout-related allow rules and
  a sandbox write rule for that repository.
  `profile.json.user.min_days_between_suggestions` is 3.
- State sizes: `state.json` ≈530 KB and `digest.md` ≈112 KB. Both are read in full by some modes, so
  the hooks must parse them quickly.
- Claude Code 2.1.339 is the version every platform fact below was checked against.

## Goals / Non-Goals

**Goals:**
- Move everything mechanical into hooks: due checks, JSON validation, commits. The model keeps judgment
  (gate, review, scoring, suggestion timing) and the one outward-facing act that needs a person, which
  is the push question.
- Keep the user's state format and location unchanged, apart from the two keys that move (see
  Migration).
- Leave a testable seam for the later packages. `run-tldr` extends the SessionStart hook, and
  `source-check` and `gap-backfill` add hooks.

**Non-Goals:**
- Feed fetching by hook, the source check, backfill, the run TL;DR and the state-repo question. These are
  work packages 2–5.
- Changing gate, review or scoring policy. The policy text is moved, not rewritten.
- Directory submission (work package 6).

## Decisions

### D1. Layout: `plugins/scout/` under a root marketplace (decided in the brief)
```
.claude-plugin/marketplace.json        → source ./plugins/scout
plugins/scout/
  .claude-plugin/plugin.json           name, version 0.2.0, userConfig
  policy.md                            the shared policy (was SKILL.md body)
  skills/suggest/SKILL.md              thin: frontmatter + "read policy, then do suggest"
  skills/refresh/SKILL.md              thin, context: fork
  skills/status/SKILL.md               thin
  hooks/hooks.json
  hooks/scout_hooks/…py                stdlib-only package shared by the hook entry points
  hooks/session_start.py, validate_json.py, commit_state.py
  README.md, LICENSE
tests/  (unittest + fixtures)   docs/   openspec/   CLAUDE.md   README.md (repo)   CHANGELOG.md
```
Alternative: plugin at the repo root with source `./`. Rejected because it copies the developer
material into every user's cache, and a root `CLAUDE.md` fails `validate --strict`.

### D2. Policy is one file read at run time; skills stay thin
Each SKILL.md holds its frontmatter (description, `allowed-tools`, `context`), the mode-specific steps
and one instruction: read the shared policy first. Alternatives: three self-contained skills (three
copies drift apart), or one skill with a mode argument (that is today's shape, and it cannot carry a
different `allowed-tools` or `context` per mode). **How the path is written** is open (O1).
`${CLAUDE_PLUGIN_ROOT}/policy.md` is preferred if skill content gets that variable substituted. The
fallback is a path relative to the skill directory.

### D3. Hooks in stdlib Python 3, one shared package
Hook entry points are `python3 "${CLAUDE_PLUGIN_ROOT}/hooks/<name>.py"`. The scripts share a small
package for state paths, settings, safe JSON loading and the hook-owned record. There is no bash wrapper:
`check-due.sh` was already Python inside bash. Python 3 becomes a stated requirement in the README.
Alternative: Node, which Claude Code itself needs. Rejected to keep the existing code and the source
check (WP3) in one language, and because the maintainer's tests are Python.

### D4. State directory: `$CLAUDE_CONFIG_DIR/scout`, else `~/.claude/scout`
Hooks resolve the state directory the way Claude Code resolves its own config directory. The default is
unchanged for everyone. This also lets the fresh-install test (empty `CLAUDE_CONFIG_DIR`) run without
touching the maintainer's real state. Skills name `~/.claude/scout/`. When the directory differs, the
SessionStart hook always adds a context line giving the resolved path, so the model uses it.
Alternative: always `~/.claude/scout` with `HOME` overridden in tests. Rejected because `claude` then
loses its credentials, and a test against the real directory risks the real state.

### D5. Commit on `Stop` and `SubagentStop`
`commit_state.py` runs on both events. It takes an exclusive `flock` on a lock file in the hook data
directory, so two sessions ending a turn at once do not race for `index.lock`. It then applies the
current "Persisting state (git)" steps 1–6, moved from model instructions into code:

1. Find the state repo with `rev-parse --show-toplevel` from the state directory. Skip if there is no
   repo, or if the state directory lies under `CLAUDE_PLUGIN_ROOT`, under the plugin cache, or inside a
   checkout whose `origin` is the scout repository.
2. Work out which files are eligible: tracked, or untracked and not ignored.
3. Check for changes with `status --porcelain -- <eligible>`. No `git commit` is used to find out.
4. Check for operations in progress (rebase-merge, rebase-apply, MERGE_HEAD, CHERRY_PICK_HEAD,
   REVERT_HEAD) before a detached HEAD. Then check that every eligible `.json` parses.
5. Run `git add -- <files>` and `git commit -m … -- <files>`.
6. On refusal or failure, record `{since, reason}` in the hook record. Never retry, unlock or
   reconfigure. Clear the record on success.

**Commit message** is `scout: <refresh|suggest|update> <ISO date> — <line>`. The kind and the line come
from diffing the committed `state.json` against `HEAD:state.json`. A new `run_log` entry makes the kind
`refresh` and its summary the line, cut to one line. A new `suggestion_log` entry makes the kind
`suggest` and its `item_id` the line. Otherwise the kind is `update` and the line lists the changed files.

**Visibility.** When a failure is first recorded in a turn, the hook prints a yellow `systemMessage` once.
After that, the SessionStart hook repeats it (spec: session-start-notice). The hook always exits 0. A
`Stop` hook that exits 2 or returns `decision: block` would force Claude to keep going, so neither is
ever used.

Alternatives considered:
- *PostToolUse per write.* It commits half-finished runs and makes a commit for every file.
- *SessionEnd.* It does not fire when a session is killed, and one long session would pile up changes.
- *Model instructions (status quo).* They failed on 2026-12-02.

### D6. Hook-owned record in the plugin data directory
The failure record and pushed/unpushed counts live in `${CLAUDE_PLUGIN_DATA}/hook-state.json`, written
atomically (temp file and rename). Hooks run outside the sandbox and can write there. The model cannot,
which is why it holds "a file only the hooks write". Uninstall deletes it, and losing a failure flag on
uninstall is acceptable. Scout's real state stays in the state directory, as the brief decided. The
`status` command reads the record: reads of `~/.claude/plugins` are allowed. Fallback if the variable
is not given to hooks (O2): `<state dir>/.scout-hooks.json`, which the commit hook never stages.

`state.json.uncommitted_since` is retired. The hooks ignore it, and the policy tells the model to drop
the key the next time it writes `state.json`.

### D7. JSON validation hook
`validate_json.py` runs as a `PostToolUse` hook with matcher `Write|Edit`. It reads `tool_input.file_path`,
resolves it with `realpath`, and acts only when the result is a `.json` file inside the resolved state
directory. On a parse error it writes `"<file>:<line>:<col>: <msg>"` to stderr and exits 2. For
PostToolUse, that output goes back to Claude. The tool has already run, so nothing is undone. Claude is
told to repair the file.

### D8. Settings: `userConfig.min_days_between_suggestions`
The option is a number with default 7, a title and a description. Hooks read
`CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS`. Skills get the value through `${user_config.…}`
substitution if supported (O3). Otherwise the SessionStart hook states it in context whenever it
differs from 7. One shared function `effective_min_days()` reads it, with this precedence:

1. a valid plugin setting;
2. `profile.json.user.min_days_between_suggestions`, during migration;
3. the default, 7.

The function returns the value and a note on which source it came from.

### D9. Tool grants (`allowed-tools`)
The brief verified that grants apply to user-typed commands, that they carry into subagents, and that
model-invoked Skill calls need one approval.

| Skill | Grants |
|---|---|
| refresh | `Read`, `Write`, `Edit`, `WebFetch(domain:genaipm.com)`, `WebFetch(domain:latent.space)`, `WebFetch(domain:tldr.tech)`, `WebFetch(domain:huggingface.co)`, `WebSearch` |
| suggest | `Read`, `Write`, `Edit` |
| status | `Read` |

`Write`/`Edit` are path-scoped (`Write(~/.claude/scout/**)`) if the interactive check (task 1.4) shows
that path scoping works in `allowed-tools`. If it does not, they are **left out** and the user approves
writes, rather than granting unscoped `Write`. Sources the user adds are not in the static list and
prompt; WP3 removes most WebFetch use. No `Bash` grants: git work is in hooks, and the push question
prompts on purpose.

**Project resolution moves to the SessionStart hook.** Profile maintenance needs `git rev-parse
--git-common-dir` and a sha256 of the summary source. As model steps, both are Bash and would prompt.
The SessionStart hook computes them from the session `cwd` and adds `project: <path>, summary-hash:
<16 hex>` to context. This addition is not in the brief. It follows from "no Bash grants", and removing
it would mean prompts on every run in a new project.

### D10. Refresh runs forked
`refresh` sets `context: fork` with a plugin agent marked `background: true`, the combination the brief
found to be allowed. Whether it truly runs in the background interactively is checked in task 1.5. If it
does not, `context: fork` alone still keeps the foreground conversation clean.

### D11. Documentation set
This change alters the architecture, so it updates README, CHANGELOG and a new `docs/diagrams/architecture.md`
(one diagram per story: install, a session's hook timeline, the commit flow). It also adds ADRs under a
new `docs/decisions/`, with `0000` as the template and real ones from `0010`, and a root `CLAUDE.md`.
`docs/REQUIREMENTS.md` becomes a short pointer to `openspec/specs/`, which is the behavioural spec in
this repo, so the requirements are not kept twice.

## Risks / Trade-offs

- **Hooks run on every turn of every session, in every project.** Mitigation: `Stop` exits within
  milliseconds when the state directory or repo is absent or nothing changed. Tests assert there is no
  output in those cases. A timing check on the real 530 KB `state.json` must stay under 300 ms.
- **The commit hook runs `git` outside the sandbox in the user's repository.** That includes the
  repository's own git hooks and any `core.fsmonitor` program. Scout respects the user's pre-commit
  hooks (a secret scanner should run) and does not set `core.hooksPath`. It relies on the sandbox's
  existing write rules, so the model cannot plant either. This
  assumption goes to the security review.
- **Mid-run snapshot.** A main-thread `Stop` can commit while a background refresh is half done. Valid
  JSON is required, but `digest.md` cannot be checked. The cost is an intermediate commit in history,
  and the next `SubagentStop` commits the rest.
- **The model-invoked refresh and unprompted suggestions need one Skill approval** (brief, Verified).
  The README says so. The Open item about `initialUserMessage` is not pursued here.
- **Upgrading is manual.** The 0.1.0 settings entries and the cloned skill must be removed by hand, and a
  leftover `check-due.sh` hook would run beside the plugin's. Mitigation: the plugin's SessionStart hook
  detects the old hook command in the user's `settings.json` (read-only) and shows a yellow line once
  per session until it is removed.
- **Ported text and code.** `SKILL.md` and `check-due.sh` are moved, not rewritten, and they arrive with
  their author's confidence. Their tasks budget a review as for new code (see tasks 3.1 and 4.1).

## Migration Plan

1. Install from the local checkout: `/plugin marketplace add ./` then `/plugin install scout@…`. Set the
   cadence to 3 in `/config`.
2. Remove the old pieces, each edit approved by the maintainer:
   - the `check-due.sh` SessionStart entry in `~/.claude/settings.json`;
   - the scout allow rules: `validate.sh` ×2, `Read`/`Edit(~/.claude/scout/**)`;
   - `WebFetch`/`WebSearch` entries only if nothing else uses them, which needs asking;
   - the sandbox write rule for the config repository, only if the backup hooks do not need it, which also
     needs asking.
3. Remove the `~/.claude/skills/scout` clone after `git status` shows it clean. Delete the tracked
   `scout/check-due.sh` and `scout/validate.sh` from the config repo, in a commit there.
4. Drop `profile.json.user.min_days_between_suggestions` once `/config` holds 3.
5. Rollback: uninstall the plugin, `git checkout` the two scripts in the config repo, restore the
   settings entries from the config repo's history, and re-clone the skill at tag `v0.1.0`.

## Open Questions

- **O1** Is `${CLAUDE_PLUGIN_ROOT}` substituted inside SKILL.md content? If not, use a path relative to
  the skill directory. This changes only the one line that names the policy.
- **O2** Is `CLAUDE_PLUGIN_DATA` passed to hook commands? If not, use the fallback in D6.
- **O3** Is `${user_config.KEY}` substituted in skill content? If not, use the SessionStart context
  line in D8.
