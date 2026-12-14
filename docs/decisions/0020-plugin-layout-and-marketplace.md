# 0020. Ship scout as a plugin in `plugins/scout/` from the repository's own marketplace

- **Status:** accepted
- **Date:** 2026-12-09
- **Pull request:** (plugin-packaging)

## Context

Scout 0.1.0 was a user skill installed by cloning this repository into `~/.claude/skills/scout`, copying
two scripts, and hand-editing `settings.json`. A Claude Code plugin can carry skills, agents and hooks,
and installs with `/plugin install`. With a marketplace source of `./` (plugin at the repo root), the
whole repository becomes the plugin, so developer material lands in every user's plugin cache. A
`CLAUDE.md` at the plugin root also makes `claude plugin validate --strict` fail (ADR 0010).

## Decision

- The plugin lives in `plugins/scout/`.
- `.claude-plugin/marketplace.json` at the repo root lists it as `scout` with source `./plugins/scout`.
- The name is `scout`, because names starting with `claude-` are reserved. The repository stays
  `claude-scout`.
- `plugin.json` declares `version`: `0.2.0-alpha.N` per merged work package, then `0.2.0`. The version
  is not checked against semver.
- The maintainer installs from the GitHub marketplace, never from the local checkout. A local-path
  marketplace loads in place, ignores `version`, and would run a dev checkout's hooks in every session.
  Development uses `--plugin-dir`.

## Trade-off

A GitHub marketplace is cloned whole into `~/.claude/plugins/marketplaces/`, so the developer material
still reaches users' disks; only the plugin cache copy is limited to `plugins/scout/`. The README says
so. Users must reinstall from 0.1.0 and remove its settings entries by hand.
