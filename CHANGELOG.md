# Changelog

All notable changes to this project will be documented in this file. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **Scout is now a Claude Code plugin**, installed from this repository's marketplace with two commands and no settings edits. Pre-release versions are `0.2.0-alpha.N`.
- **Three commands**: `/scout:suggest`, `/scout:refresh` and `/scout:status`. The refresh runs in the background. Routine runs don't ask for permission, and neither does a command Claude starts itself.
- **Session-start notices**, at most three lines, shown only when something needs you:
  - state that isn't being committed, and why;
  - a `state.json` that can't be read, with the commit to restore it from;
  - leftovers from 0.1.0;
  - scout going quiet while items are waiting, counted in days you actually used Claude Code.

  Before setup, one line tells you to run `/scout:suggest`.
- **A suggestion log**: every suggestion and your reaction to it are recorded, and `/scout:status` shows the last few.
- **"Days between suggestions" is a setting** in `/config`. A value set in 0.1.0's profile keeps working until you set it there, and scout reminds you.
- A state file that Claude writes as invalid JSON is caught and repaired straight away.

### Changed
- **BREAKING:** state moves from `~/.claude/scout/` to `~/.scout/`.
- **BREAKING:** `/scout [mode]` becomes `/scout:suggest`, `/scout:refresh` and `/scout:status`.
- **BREAKING:** scout commits its state only when `~/.scout/` is a git repository of its own, never into a repository that merely contains it.
  - Its commits never run programs named in that repository's settings.
  - Anything that looks like a key or token is refused.
  - Pushing is always asked first, and never goes to a public repository.
- Onboarding asks two questions, learning goals and sources, then starts the first refresh. The suggestion cadence moved to the setting.
- The suggestion cap is a minimum number of days between suggestions (default 7), instead of a count per week.
- The README is rewritten for users. New sections cover what a refresh costs and fetches, what runs on your machine, what your state holds, and how to uninstall.

### Fixed
- The default AINews source now reads `https://latent.space/feed`; the old `news.smol.ai` feed stopped updating on 2026-09-09. If your profile still lists the old URL, change it.

### Removed
- **BREAKING:** the single-file install, the helper scripts it needed (`check-due.sh`, `validate.sh`), and the allow rules the 0.1.0 README asked you to add.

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
