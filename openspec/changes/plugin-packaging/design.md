# Design

## Context

See proposal.md and `docs/plugin-release-brief.md`, including its "Revisions 2026-12-09". Facts this
design rests on, checked against the docs on code.claude.com and the CLI at 2.1.339 by the plan's
core-assumptions review on 2026-12-08, and spot-checked on 2026-12-09:

- `~/.claude/` is a protected path. File-tool writes there prompt, or go to the auto-mode classifier,
  whatever the allow rules say. `Write(path)` rules never match. `Edit(path)` rules cover every
  file-editing tool.
- Hooks on one event run **in parallel**. On `Stop` and `SubagentStop`, exit 2, `decision: block` and
  `additionalContext` all keep Claude going. On `PostToolUse`, exit 2 sends stderr to Claude. Async hook
  output reaches Claude on the next turn and is not shown to the user. `SessionStart` also fires on
  resume, clear and compact, and a matcher selects `startup`.
- `${CLAUDE_PLUGIN_ROOT}` and `${user_config.KEY}` (non-sensitive) are substituted in SKILL.md.
  `CLAUDE_PLUGIN_DATA` and `CLAUDE_PLUGIN_OPTION_<KEY>` reach hooks. The latter is exported for every
  option, so a manifest `default` would hide whether the user set a value.
- `AskUserQuestion` is not available in subagents, so it is not available in `context: fork` skills.
  `background` is a skill frontmatter field. `SubagentStop` input carries `agent_type`, namespaced as
  `scout:<agent>`.
- A marketplace added from a local path loads in place and ignores `version`. A GitHub marketplace is
  cloned whole, and only the plugin directory is copied to the cache.
- The `userConfig` dialog appears on in-session `/plugin install` and in the `/plugin` UI, not on
  `claude plugin install` from the shell, and not on update.

Today's state: `SKILL.md` (≈20 KB) at the repo root, no tests. The maintainer's state is in
`~/.claude/scout/`, committed into their config repository. `state.json` is ≈530 KB and `digest.md` ≈112 KB.

## Goals / Non-Goals

**Goals:**
- Hooks own everything mechanical. The model keeps judgment and the one outward act that needs a
  person: the push question.
- No hook trusts a file the model can write without checking it, and no hook runs a program a
  repository names.
- A seam for the later packages.

**Non-Goals:**
- Feed fetching, the source check, backfill, the TL;DR and the backup question (packages 2–5).
- Changing gate, review or scoring policy.

## Decisions

### D1. Layout (decided in the brief)
```
.claude-plugin/marketplace.json            → source ./plugins/scout
plugins/scout/
  .claude-plugin/plugin.json               name, version, userConfig
  policy.md                                shared policy
  skills/{suggest,refresh,status}/SKILL.md thin; refresh and the card/report steps fork
  agents/refresher.md, agents/reader.md    named agents, so SubagentStop can tell them apart
  hooks/hooks.json, hooks/*.py, hooks/scout_hooks/ (stdlib package)
  README.md, LICENSE
tests/  docs/  openspec/  CLAUDE.md  CHANGELOG.md  README.md
```

### D2. State in `~/.scout/`, grants by exact file
`~/.scout/` is outside the protected directory. Each skill's `allowed-tools` lists
`Edit(~/.scout/state.json)`, `Edit(~/.scout/digest.md)`, `Edit(~/.scout/profile.json)` and
`Read(~/.scout/**)`, as each skill needs them. No grant covers `~/.scout/.git/**`, so a write there is
put to the user. The README says not to add `~/.scout` allow rules to settings, because settings allow
rules also widen the Bash sandbox's write list, which skill grants do not.

`SCOUT_STATE_DIR` overrides the location for tests. When it is set, the SessionStart context names the
directory, and writes prompt, because the grants name the default path. That is acceptable in tests.

Alternatives:
- Keep `~/.claude/scout/`. Every write then prompts.
- A plugin `PreToolUse` hook approving writes. It is unverified against protected paths, and a bug in
  it would mean silent writes to `settings.json`.

### D3. Hooks: stdlib Python 3, exec form, one package
Commands use the exec form (`args`), because the maintainer's path contains a space. Shared helpers in
`scout_hooks`:
- state paths;
- `effective_min_days()` (D8);
- `safe_read()`: `O_NOFOLLOW` where it applies, `fstat` regular-file check, size cap;
- atomic record writes in `${CLAUDE_PLUGIN_DATA}` (`mkstemp` + `os.replace`);
- `strip_controls()` for any interpolated text;
- `render(lines)`, which enforces the grammar and the budget (D7).

The README states Python 3 as a requirement, and Linux, macOS and WSL as supported platforms.

### D4. One sequential entry point for `Stop` and `SubagentStop`
`on_stop.py` is the only handler on both events. Hooks on one event run in parallel, so anything that
must happen in order goes through this one script, under an `flock` on the record. In this package it
runs the commit. `run-tldr` adds the announcement before it, and `state-repo-onboarding` adds a
detached push after it. It never exits non-zero, and never emits `decision` or `additionalContext`.

### D5. The commit
1. Resolve the state directory to its real path. If `<state>/.git` is not a **directory**, skip. A
   gitfile is refused and recorded. With no repository, skip silently.
2. **Repository checks**, by reading files with no git involved:
   - no `commondir`;
   - `.git/config` parsed with `configparser` holds only allowlisted sections and keys:
     `core.{repositoryformatversion, filemode, bare, logallrefupdates, ignorecase, precomposeunicode}`,
     `remote.origin.{url, fetch}`, `branch.<name>.{remote, merge}` and `user.{name, email}`;
   - no `include`/`includeIf` section, and no `extensions` beyond `objectformat`.

   Anything else means refuse, and record the section and key. `info/attributes` is not checked: it can
   only reference drivers defined in config, and the config is checked.
3. **Environment**: drop every `GIT_*` variable. Run
   `git --git-dir=<state>/.git --work-tree=<state> -c core.fsmonitor=false -c core.hooksPath=<empty dir
   in plugin data> -c commit.gpgsign=false …`. The user's global git config still applies: it is theirs,
   and the sandbox keeps the model out of it.
4. **Eligibility and change**: `status --porcelain -- state.json digest.md profile.json`. An empty result
   means skip.
5. **Safety**: in-progress operations first, then a detached HEAD, then JSON parse. Invalid JSON is
   recorded only when it was already invalid at the previous turn end; the record keeps
   `invalid_since_turn`.
6. **Secret scan**: PEM private-key headers and common token shapes (GitHub `gh[pousr]_`, `github_pat_`,
   AWS `AKIA…`, Slack `xox[baprs]-`, OpenAI and Anthropic `sk-…` and `sk-ant-…`, generic
   `-----BEGIN … PRIVATE KEY-----`). A match means refuse, recording the file and pattern name but never
   the text. The patterns lean broad: a false refusal costs a warning, a missed secret costs a
   published key, so the warning is the cheap direction of error.
7. `add -- <files>`, then `commit -m "scout: <kind> <date> — <line>" -- <files>`. The kind and line come
   from comparing `state.json` with `HEAD:state.json`: a new `run_log` entry makes it `refresh`, a new
   `suggestion_log` entry makes it `suggest`, otherwise `update`.
8. Failures are recorded as `{since, reason, action}` with a fixed table of actions per reason. The user
   is told once by `systemMessage` at that turn end, then by SessionStart. A success clears the record.

Alternatives for the trigger:
- PostToolUse per write: it commits half-finished runs.
- SessionEnd: it does not fire when a session is killed.
- Model instructions: these failed on 2026-12-02.

### D6. Hook record
`${CLAUDE_PLUGIN_DATA}/record.json`. It holds failure records, notices shown per day, the active-day
list, the first day an item was eligible, and option names already announced. It is protected
(`~/.claude/plugins`), so the model's writes there need approval. No security decision depends on it
alone: commit consent is the repository's existence (D5.1). If `CLAUDE_PLUGIN_DATA` is missing, hooks
that need the record do nothing and say so once. There is no fallback into the state directory.

**How `status` reads the record.** The docs substitute `${CLAUDE_PLUGIN_DATA}` only in Bash rules of
`allowed-tools`, not in `Read` rules (ADR 0010). So hooks mirror a read-only view of the record to
`~/.cache/scout/record-view.json`. That fixed path sits
outside the protected directory, and the plugin grants `Read(~/.cache/scout/**)` on it. Hooks write
there with the same `mkstemp`/no-follow rules. Later packages put the feed cache in the same
directory.

### D7. Session-start rendering
- Matcher `startup`.
- Candidates are ranked: persistence, unreadable state, source fail, leftovers, gaps, silence, new
  option, setup, information.
- At most three lines, then `Scout: N more, see /scout:status`.
- Once per day per kind, except persistence.
- Warnings in yellow (`33`) and the rest uncoloured. `run-tldr` adds cyan.
- Context for Claude:
  - due notices;
  - the project path and summary hash, found by reading `.git` (file or directory, `commondir`) with
    no git process;
  - the state directory when it is not the default;
  - effective settings when they are not the defaults.
- **Silence** uses the active-day list. The threshold is `max(7, 2 × min_days)`, counted from the later
  of `last_suggestion_date` and the record's `first_eligible`.
- **Leftovers**: a `check-due.sh` command in the user's `settings.json` (read-only), and
  `~/.claude/skills/scout/SKILL.md` whose frontmatter name is `scout`.

### D8. Settings
`userConfig.min_days_between_suggestions` is a number with no `default`. Precedence: a valid setting,
then the profile key, then 7. The function returns the value, its source and a mismatch flag. The policy
says to drop the profile key only when it equals the setting. New options are announced once:
`plugin.json`'s option names are compared with the record's `announced` list.

### D9. Commands
- `suggest` runs in the **main thread**, because onboarding needs `AskUserQuestion`. When a profile
  exists, it builds the card through the `reader` agent (fork), which reads state and digest and
  returns `{item_id, card}`. The main thread prints the card and asks for the reaction, and the policy
  updates `state.json` and `suggestion_log`.
- `refresh` uses `context: fork` with `agent: scout:refresher` and `background: true`. Observed
interactively, the fork runs while the user keeps typing (ADR 0010). A `SubagentStop` hook's
`systemMessage` is not shown, so `on_stop.py` repeats a warning first raised there at the next
main-thread `Stop`. The agent name
  must carry the plugin namespace: a bare `refresher` silently runs as `general-purpose` (ADR 0010). Without a profile it
  stops at once.
- `status` uses the `reader` fork for the report. The main thread asks the push question if one is due.

**How each command gets the shared policy.** `policy.md` exists once, in the plugin. Each SKILL.md
inlines it at invocation with `` !`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/show-policy"` ``, under the exact
allow rule `Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/show-policy")`. A `Read` of the plugin directory
would prompt: `${CLAUDE_PLUGIN_ROOT}` is not substituted in `Read` rules, and `cat` outside the
working directory is refused (ADR 0010).

**The `reader` agent** reads the state and digest, and for `suggest` it also records the suggestion
and the user's reaction in `state.json`. So the main thread never reads the feed-derived files. The
skill's grants carry into the agent the skill spawns.

**Model-invoked commands**: a plugin `PreToolUse` hook on `Skill` returns `allow` only when
`tool_input.skill` is exactly `scout:refresh`, `scout:suggest` or `scout:status`. Status was added on
2026-12-14 (maintainer's decision), because users ask for it in words and it only reads. The probe in ADR 0010 showed it works,
and that a sibling skill it does not name is still denied. A model-invoked skill with `allowed-tools`
otherwise needs approval each time. Either way, the policy says to announce in one sentence
and not to retry after a refusal.

### D10. Versions and the maintainer's install
The manifest is `0.2.0-alpha.1` on merge if `validate --strict` accepts pre-release versions (task 2.1).
The maintainer installs from the GitHub marketplace, because a local-path marketplace loads in place,
ignores `version`, and would run a dev checkout's hooks in every session. Development uses
`--plugin-dir`.

### D11. Documentation
- README, CHANGELOG, `docs/diagrams/architecture.md` (install; session hook timeline; commit flow).
- ADRs in `docs/decisions/` (template `0000`, real ones from `0010`).
- A root `CLAUDE.md`, and `docs/REQUIREMENTS.md` as a pointer to `openspec/specs/`.
- Tracked docs name no personal remotes or sandbox rules.

## Risks / Trade-offs

- **Hooks on every turn of every session.** `on_stop.py` returns in milliseconds when `~/.scout/.git` is
  absent or nothing changed, and tests assert silence. Timing on a 600 KB `state.json` stays under
  300 ms.
- **Config allowlist too strict.** A user's legitimate key, such as `core.autocrlf`, is refused. The
  warning names the key, and the allowlist grows by ADR, not by loosening at runtime. This is the cheap
  direction.
- **The user's pre-commit hooks don't run on scout commits** (`hooksPath` emptied). Accepted: the
  repository holds only scout state, and the secret scan stands in for a scanner.
- **Mid-run snapshot.** A main-thread `Stop` can commit while a forked refresh is mid-way. Invalid JSON
  blocks the commit. Otherwise the cost is an intermediate commit.
- **Model-invoked approval.** If the probe fails, a daily refresh needs one approval, which the README
  says.
- **Ported text and code.** `SKILL.md` and `check-due.sh` are budgeted as new code (tasks 3.1, 4.1).

## Migration Plan

Done after this package merges and the GitHub `main` carries the plugin. Each settings edit is shown to
the maintainer first.

1. **Remove 0.1.0 first**:
   - the `check-due.sh` SessionStart entry and the scout allow rules in `~/.claude/settings.json`;
   - the `~/.claude/skills/scout` clone, if clean;
   - the Scout section of the global `~/.claude/CLAUDE.md`, rewritten for `/scout:*` and `~/.scout/`.
2. **Move state**: copy the three files from `~/.claude/scout/` to `~/.scout/` and validate them. Remove
   `scout/` from the config repository in a commit there. The dedicated `scout-state` repository at
   `~/.scout/` comes with `state-repo-onboarding`. Until then, state in `~/.scout/` is not committed,
   and the README says so. Optionally, carry history over with `git filter-repo --path scout/`.
3. **Install** from the GitHub marketplace in-session, so the settings dialog appears, and set the
   cadence to 3.
4. Rollback: uninstall the plugin, restore the config-repo commit and the settings entries from history,
   and re-clone at `v0.1.0`.
