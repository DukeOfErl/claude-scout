# Proposal

## Why

Scout's state holds weeks of dated sightings and reviews, and nothing restores it after a lost disk. In
0.1.0 it is committed only if the user happens to keep `~/.claude/scout/` in a repository of their own,
which a new user will not. The brief decides that onboarding should offer a private backup repository,
and that a repository holding nothing but scout state may push by itself, when the user opts in.
Work package 5 of `docs/plugin-release-brief.md`; release 0.2.0 needs it.

## What Changes

- Onboarding gains a **state-backup question** in the same dialog. The brief calls it "the fourth
  question", written before `plugin-packaging` moved the cadence question into `userConfig`, so it is
  now the third. When the state directory is not in a repository, the choices are: create a new private
  repository, or no backup. When it already is, the choices are: use that repository, or no backup.
- **Creating a repository** initialises the state directory as a repository with an allowlist
  `.gitignore` that admits only the three state files. It makes the first commit and, if GitHub's CLI is
  available and authenticated, creates a **private** GitHub repository and pushes to it. The user is
  told each step before it happens.
- Existing installs are asked **once**, at the next foreground command, only if they have no repository
  and have not answered before.
- A new **auto-push setting** (`userConfig`, default off). With it on, the commit hook pushes after
  each commit, but only for a **dedicated** repository: the state directory is the repository's top
  level and it tracks only scout's files. The remote must be verified private, and every outgoing commit
  must be scout's. Otherwise the ask-first rule stands. A shared repository is always ask-first.
- "No backup" is respected even when the state directory happens to be inside a repository.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `onboarding`: the dialog gains the backup question, and existing installs are asked once.
- `state-persistence`: the push rule allows auto-push for a dedicated, verified-private repository with
  the setting on. Repository creation and the "no backup" choice are added.
- `user-settings`: adds the auto-push switch.

These capabilities are introduced by `plugin-packaging`. This change archives after it, because its
MODIFIED deltas need those specs to exist (`openspec validate` notes this as info today).

## Impact

- Policy: the onboarding text and the once-only ask for existing installs. `profile.json` gains
  `state_backup: {mode, decided}`, a user decision with no scalar setting, so it belongs in the profile.
- `commit_state.py` gains the "none" check, the dedicated-repo test, the visibility check through `gh`
  (cached for a day in the hook record) and the push step with a timeout. Push failures are recorded like
  commit failures.
- Needs `git`. GitHub creation needs `gh`. Without `gh`, a local repository is created and the user is
  told how to add a remote.
- README: backup options, what auto-push does, and never public. CHANGELOG.
