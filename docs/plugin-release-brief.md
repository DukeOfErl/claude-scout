# Plugin release brief

Input for the OpenSpec proposals on branch `plan/plugin-release`. It records what was decided, what was
verified and against which version, and what is still open, so the proposals start from decisions rather
than from a conversation. Decisions were made with the maintainer between 2026-11-10 and 2026-12-08.

## Goal

Turn scout from a single-file user skill into a Claude Code plugin that installs in two commands, needs no
hand edits to `settings.json`, and keeps working when the user is away for weeks. Release as 0.2.0.

## Decided

- **Plugin, three commands**: `/scout:suggest` (default behaviour of today's `/scout`), `/scout:refresh`,
  `/scout:status`. One shared policy file read by all three, not three copies of the policy.
- **Plugin name `scout`** (a name starting `claude-` is reserved and fails validation). Repo stays
  `claude-scout`. `plugin.json` sets `version`; without it every commit is a release.
- **Layout**: the shipped plugin lives in `plugins/scout/`; the repo root holds the marketplace file,
  OpenSpec, tests, fixtures and the developer docs. Both layouts are documented (plugin at the repo root
  with marketplace source `./`, or `plugins/<name>/` as in Anthropic's own marketplace). The subfolder is
  required here because with source `./` the whole repo is copied into every user's plugin cache, and
  users must not get the developer material: project `CLAUDE.md`, `docs/`, ADRs, OpenSpec. A `CLAUDE.md`
  at the plugin root would also make `claude plugin validate --strict` fail ("not loaded as project
  context").
- **Own marketplace** in this repo (`.claude-plugin/marketplace.json`, entry source `./plugins/scout`).
- **State stays in `~/.claude/scout/`**, not `${CLAUDE_PLUGIN_DATA}` (deleted on uninstall, and inside the
  protected `~/.claude/plugins`) and not per project (would put a cross-project profile into code repos).
- **State is committed by a hook**, not by instructions to the model. Evidence: the 2026-12-02 run changed
  all three state files, never committed them, and never set `uncommitted_since`. Hooks run outside the
  sandbox, so this also removes the need for a sandbox `allowWrite` on the state repo.
- **JSON validation by a PostToolUse hook** on `Write|Edit` under `~/.claude/scout/`, replacing
  `validate.sh` and its allow rule (exit 2 sends the error back to Claude).
- **Feeds are fetched by a hook** (async, at session start) into a local cache the model reads, so the
  predictable fetching needs no WebFetch grants. Must be stated in the README, with a `userConfig` switch
  to turn it off.
- **Gap resilience (option A)**: after an absence, refresh backfills from each source's dated archive.
  Each source gets an optional `archive` entry; a run reports a gap longer than any source can cover.
  Measured 2026-11-10: TLDR's feed reaches ~4 weeks, AINews's ~2 weeks (archive listing at
  `latent.space/archive` covers the rest), GenAI PM wiki has no dated history.
- **Source check**: a script (standard-library Python) run at onboarding, when sources change, and daily.
  Per source: reachable, parseable, entries dated, publishing cadence, window depth, archive configured.
  Across discovery sources: at least two, and measured overlap (share of linked targets seen in at least
  two sources). Verdict pass/warn/fail. **Failures are reported to the user clearly and concisely.**
  Tests use recorded feeds, no network, and must first show a dead feed, an undated feed and a single
  discovery source each produce FAIL.
- **What the user sees after a refresh**: one plain TL;DR line in the foreground session, and once more at
  the next session start (dim cyan `systemMessage`, distinct from the yellow warnings). **When nothing
  changed it says so plainly ("No changes"), never silence.**
- **`userConfig` for simple settings** (decided 2026-12-08), the documented plugin mechanism: prompted at
  install, stored in `settings.json`, editable in `/config`, passed to hooks as
  `CLAUDE_PLUGIN_OPTION_<KEY>`. It holds minimum days between suggestions (replacing
  `profile.json.user.min_days_between_suggestions`, which needs a migration), feed fetching on/off, and
  auto-push for a dedicated state repo. `profile.json` keeps only what `userConfig` cannot express:
  sources with roles, learning goals, the project profile. plugin-dev's `.claude/<plugin>.local.md`
  pattern was rejected: it predates `userConfig` and is per project, while scout's settings are per user.
- **Onboarding shrinks** to what `userConfig` cannot hold: learning goals, sources, and the state repo.
- **Optional private state repo**, offered in onboarding: create a new private repo / use the repo it is
  already in / no backup. A dedicated scout-only repo may auto-push (the `userConfig` switch, off by
  default); a shared repo keeps ask-first. Never push state to a public repo.
- **`allowed-tools` frontmatter** carries the refresh skill's tool grants (see Verified).
- **Directory submission** (claude.ai/directory) is an optional final step, only after checking the
  platform support table: the directory reaches claude.ai and Cowork users, where local files, hooks and
  git probably do not work.
- **Dropped**: the single-file "copy SKILL.md" install path.

## Verified (with versions)

- Plugin manifest, components, loading, publishing and hooks docs on code.claude.com, read 2026-11-10 and
  2026-11-17: plugins cannot ship permission rules (`settings` takes only `agent`, `subagentStatusLine`);
  hooks, MCP servers and file tools run outside the Bash sandbox; a `--plugin-dir` copy replaces an
  installed plugin of the same name for that session; third-party marketplaces do not auto-update by
  default.
- **`allowed-tools` probe, Claude Code 2.1.339, headless `claude -p`, user settings excluded**
  (throwaway plugin; to be committed as a regression test):
  - control skill without `allowed-tools`: WebFetch and Write **denied** (the probe can fail)
  - user-typed slash command: **allowed**, and the grant carried into a spawned `web-fetch` subagent
  - `context: fork`: **allowed**; `context: fork` with a plugin agent marked `background: true`: **allowed**
  - **the model invoking the skill through the Skill tool, from the main thread or a subagent: the Skill
    call itself was denied.** A hook-driven refresh is model-invoked, so it needs one approval.
  - Not verified: interactive behaviour (expected: a one-time prompt), whether the background agent truly
    ran in the background (headless waits), path-scoped rules such as `Write(~/.claude/scout/**)`.
- OpenSpec 2.1.0 (npm latest on 2026-11-17), skills project-scoped.
- plugin-dev 0.1.2 (official marketplace): useful for its `plugin-validator` and `skill-reviewer`
  agents; its scaffolding predates `userConfig`, `claude plugin validate` and `context: fork`.

## Work packages (one OpenSpec change and one branch each)

1. `plugin-packaging`: manifests, three skills plus shared policy, hooks (session-start nudge, JSON
   validation, state commit), `allowed-tools`, README install rewrite, migration of the maintainer's own
   install. Done when `claude plugin validate --strict` passes, a fresh install into an empty config
   directory shows the three commands and fires the hooks, and a deliberately broken JSON write is caught.
2. `run-tldr`: the one-line summary, including "No changes".
3. `source-check`: script, tests, user-facing failure reports, feed fetching in a hook.
4. `gap-backfill`: per-source archive, gap detection using the window depth from 3.
5. `state-repo-onboarding`: the fourth onboarding question.
6. Directory submission (optional).

Release 0.2.0 after 1, 2 and 5.

## Reviews

- **On the plan**, three independent agents before any code: security (unintended content committed to a
  repo, hooks with full user access, pushing, what ships in the plugin), core assumptions (each claim in
  Verified and Decided, and what breaks if it is wrong), user experience (install, onboarding, messages,
  failure reports).
- **On the implementation**, the same three angles per work package before merge, plus `/code-review`,
  `claude plugin validate --strict`, plugin-dev's `plugin-validator` and `skill-reviewer`, and fault
  seeding for the source check and the state-commit hook.

## Open

- Interactive confirmation of the `allowed-tools` findings above.
- Whether a SessionStart hook's `initialUserMessage` could start `/scout:refresh` as a user-typed command
  (no Skill approval needed) without hijacking the session; untested idea, possibly a bad one.

## Revisions 2026-12-09 (after the plan reviews)

Three reviews of the first proposals (security, core assumptions, user experience) contradicted several
platform assumptions above. The maintainer then decided four points. The OpenSpec changes carry the
detail. This section records what the brief above no longer gets right.

- **State moves to `~/.scout/`** (reverses "State stays in `~/.claude/scout/`"). `~/.claude/` is a
  protected path: file-tool writes there prompt or go to the auto-mode classifier, whatever the allow
  rules or `allowed-tools` say (permission-modes docs, read 2026-12-08). Outside it, exact
  `Edit(~/.scout/<file>)` grants work. `Write(path)` rules never match, and `Edit(path)` covers all file
  tools.
- **Commits only into a repository opened for scout.** The hook commits only when `~/.scout/` is itself
  a repository's top level: created at onboarding, or cloned there to restore. It never commits into an
  enclosing repository. It checks the repository before running git (no gitfile, no `commondir`, config
  keys on an allowlist), runs git without repository-supplied programs, and refuses secret-like content.
  The "use the repo it's already in" onboarding choice is dropped.
- **GenAI PM is a `snapshot` source.** Its listing has no per-entry dates (measured 2026-12-08). A
  snapshot warns instead of failing on undated entries, and fails when its item links have not changed
  for 14 days.
- **Onboarding has two questions**, learning goals and sources, and `state-repo-onboarding` adds the
  third, backup. "The fourth onboarding question" above is stale.
- **Hooks on one event run in parallel**, so `Stop`/`SubagentStop` have one sequential entry point.
- **Hooks never write scout state.** The TL;DR and failure records live in the plugin data directory,
  and the feed cache in `~/.cache/scout/`.
- **Run TL;DR colour is cyan, not dim cyan**, because dim is near-invisible on light themes.
- **Versions**: merged work packages carry `0.2.0-alpha.N`, and the release is `0.2.0`.
- **Maintainer's install** comes from the GitHub marketplace. A local-path marketplace loads in place,
  ignores `version`, and would run a dev checkout's hooks in every session.
- **Open item closed**: a SessionStart `initialUserMessage` applies only with `-p`, so it cannot start
  `/scout:refresh` interactively. Instead, a plugin `PreToolUse` hook approving only `scout:refresh` and
  `scout:suggest` is probed in `plugin-packaging` task 1.3.
