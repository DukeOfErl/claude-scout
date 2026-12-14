# Changelog

All notable changes to this project will be documented in this file. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Scout is a Claude Code plugin** (`plugins/scout/`), installed from this repository's own marketplace: `/plugin install scout --marketplace DukeOfErl/claude-scout`. The version is `0.2.0-alpha.1` until 0.2.0.
- Three commands that share one policy file: `/scout:suggest`, `/scout:refresh` and `/scout:status`. Each command inlines the policy at invocation and carries exact tool grants, so routine runs do not prompt.
- `refresh` runs forked in the background. `suggest` and `status` read state through a dedicated agent, so text derived from sources never enters the main conversation.
- **Hooks**, written in stdlib Python:
  - At session start: due notices for Claude, and at most three lines for the user. Lines cover persistence failures, an unreadable `state.json` (with the last good commit), 0.1.0 leftovers and silence counted in active days. A setup hint shows before onboarding. The current project is resolved without running git.
  - Validation of state JSON on write; the error goes back to Claude, which repairs the file.
  - A plugin hook approves only scout's own three commands (`scout:refresh`, `scout:suggest`, `scout:status`) when Claude invokes them.
  - The state commit at the end of each turn (see Changed).
- The minimum days between suggestions is a plugin setting (`userConfig`), with no manifest default. A value left in `profile.json` from 0.1.0 is used until the setting is set. New plugin options are announced once.
- Tests (`python3 -m unittest discover -s tests -t .`), ADRs in `docs/decisions/`, diagrams in `docs/diagrams/`, and a developer `CLAUDE.md`.
- `state.json.suggestion_log`: one entry per suggestion (`date`, `item_id`, `prompted`, `project`, `context`, `reaction`), so how often scout speaks, and whether it was asked to, can be read back. `status` shows the last few.
- The SessionStart hook watches for silence. It tells the session when a suggestion is due (the cap has passed and an item is eligible), and when nothing has been suggested for 7 days it warns the user directly through `systemMessage` that scout may not be firing. The warning prints in yellow (ANSI 33); Claude Code was seen rendering it on 2026-11-10. The README's hook step describes it. It now prints one JSON object (`systemMessage` for the user, `hookSpecificOutput.additionalContext` for Claude) instead of plain text.
- State persistence: when `~/.claude/scout/` sits in a git working tree other than the skill repo, every run that changes state ends with a commit of the three state files, staged and committed by explicit path so nothing else the user had staged is swept in. Ignored, untracked state files are left alone, an unchanged state is not committed, and nothing is committed on a detached HEAD or during a rebase, merge, cherry-pick or revert. A commit that fails or is refused is recorded as `state.json.uncommitted_since` (cleared before the next commit is staged) and reported, never worked around. Pushing happens only in a foreground session, at most one question per conversation, after the user has seen every commit that would go, including any that are not scout's. Never to a public remote (checked for GitHub remotes), and never from a background run. A rule keeps material the user holds apart from their code repositories out of scout state.

### Changed
- **BREAKING:** state moves from `~/.claude/scout/` to `~/.scout/`, outside Claude Code's protected config directory, where exact grants let scout write without prompts.
- **BREAKING:** `/scout [mode]` becomes `/scout:suggest`, `/scout:refresh` and `/scout:status`.
- **BREAKING:** state is committed by a hook, not by the model. Commits happen only when `~/.scout/` is itself a git repository, never into a repository that merely encloses it. Before git runs, the hook checks the repository: no gitfile, no `commondir`, config keys on an allowlist. Git runs with inherited `GIT_*` removed, the fsmonitor and repository hooks off, and no signing. Content that looks like a secret is refused. Failures and the unpushed count are recorded where only hooks write, and `uncommitted_since` is retired.
- Onboarding asks two questions (learning goals, sources), runs only through `/scout:suggest`, and ends by starting the first refresh. The cadence question moved to the plugin settings.
- Suggestion cap is now a minimum gap rather than a per-week count: `profile.json.user.max_suggestions_per_week` is replaced by `min_days_between_suggestions` (default 7). The old key could not be enforced from the single `state.json.last_suggestion_date` the skill stores — counting suggestions within a window needs a list of dates, while a minimum gap needs only the most recent one. Onboarding, the `suggest` cap rule and the README now describe the gap.

### Fixed
- The default AINews channel now points to `https://latent.space/feed`, where the newsletter is published. The old default, `https://news.smol.ai/rss.xml`, still answers but its newest item is from 2026-09-09. Existing installs keep whatever `profile.json.sources` lists, so change the URL there too, and replace the `WebFetch(domain:news.smol.ai)` allow-rule with `WebFetch(domain:latent.space)`.

### Removed
- **BREAKING:** the single-file install (copying `SKILL.md`), the repo-root `SKILL.md`, `scripts/check-due.sh` and `scripts/validate.sh`, and the allow rules the README asked users to add.

## [0.1.0] - 2026-08-13

### Added
- Pain-point-first README (title, problems/solution table), with a minimal skill-only install path, optional helpers, a prominent first-run section, and an MIT license note.
- Three-selection onboarding in one dialog (suggested learning goals, defaults-or-changes sources, confirm-style cadence); layout mock-validated.
- Repo root is the skill directory itself: install by cloning into `~/.claude/skills/scout`, update with `git pull`; helper scripts are copy-on-install by design.
- Initial public version of the scout skill, generalized from a personal GenAI-tracking setup:
  - discovery/corroboration source model with per-user swappable sources (`profile.json`) and a fitness check for added channels
  - traction gate for emerging tools (≥2 independent channels ≥14 days apart + third-party usage evidence) and concepts (two independent voices)
  - promotion review on shortlist entry: negative-signals search, comparables check with replacement, four-dimension 1–5 scoring (standard / emerging / friction / value)
  - re-evaluation paths for shortlist leavers: activity trigger, monthly `revisit_if` sweep, decline cooldown
  - auto-built living project profile: ask-once tracking (track / decline / defer), summaries self-filled from CLAUDE.md/README with hash-based refresh, activity decay, decline-driven corrections
  - suggestion cards with star scores, caveats, alternatives, dual citation, and a weekly cap (configurable); `suggest` is the default mode
  - SessionStart hook for daily background refresh (`scripts/check-due.sh`) and an allow-listable JSON validator (`scripts/validate.sh`)
