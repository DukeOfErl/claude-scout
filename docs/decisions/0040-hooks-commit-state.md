# 0040. A hook commits state, only into a repository opened for scout, after checking it

- **Status:** accepted
- **Date:** 2026-12-09
- **Pull request:** (plugin-packaging)

## Context

In 0.1.0 the model committed state by following instructions. On 2026-12-02 a refresh changed all three
state files and committed none of them. Hooks run outside the sandbox with the user's permissions, and
the plan's security review showed that git run there executes whatever a repository's config names
(`core.fsmonitor`, includes, filter drivers). In a scratch repository, a `commondir` redirect made
`git status` run a planted program. Committing into whatever repository encloses the state directory
could also publish a user's project summaries through a public dotfiles repository.

## Decision

- One `Stop`/`SubagentStop` entry point (`on_stop.py`) commits the three state files. Hooks on one event
  run in parallel, so everything ordered at turn end goes through it.
- It commits only when the state directory is itself a repository's top level. Commit consent is that
  repository existing, never a flag the model can write.
- Before any git process: `.git` must be a real directory, there must be no `commondir`, and the
  repository config may hold only allowlisted keys, parsed without git.
- Git runs with `GIT_*` removed, explicit `--git-dir`/`--work-tree`, `core.fsmonitor=false`, an empty
  `core.hooksPath`, `--no-verify` and `commit.gpgsign=false`.
- It refuses:
  - during a rebase, merge, cherry-pick or revert, checked before a detached HEAD;
  - on JSON still invalid at a second turn end;
  - on secret-like content, recording the pattern name but never the text.
- Failures go into the hook record, shown once at the turn and then at every session start.

Evidence: `tests/test_commit_state.py` (30 tests on real temporary repositories). Fault seeding of 11
defects, recorded in the plugin-packaging 6.3 commit: 10 were caught by their intended test. One
accepted survivor: `--no-verify` is redundant with the empty `hooksPath`. Seeding also found a weak test
for inherited `GIT_*` variables, since fixed by adding `GIT_INDEX_FILE`.

## Trade-off

- The config allowlist is strict. A legitimate key such as `core.autocrlf` is refused by name, and the
  list grows by ADR, not at runtime. A false refusal costs a warning.
- The user's own pre-commit hooks do not run on scout commits. The secret scan stands in for a scanner,
  and its patterns lean broad.
