# Proposal

## Why

Scout's state holds weeks of dated sightings and reviews, and nothing restores it after a lost disk.
After `plugin-packaging`, scout commits only when `~/.scout/` is itself a repository, which a new user
will not have. The brief decides that onboarding should offer a private repository for scout, and that a
repository holding nothing but scout state may push by itself when the user opts in. Committing is
automatic once the user has opened such a repository (maintainer's decision, 2026-12-09). Work package 5
of `docs/plugin-release-brief.md`; release 0.2.0 needs it.

## What Changes

- Onboarding gains a **backup question** in the same dialog. The brief's "fourth question" is now the
  third, because the cadence moved to settings. It has two choices:
  - **"Create a private repo for scout (`scout-state`)"**. Without GitHub's CLI, the option says
    plainly that history then stays on this disk only.
  - **"No backup"**.

  When `~/.scout/` is already a repository, for example a clone restored on a new machine, the question
  is not asked, and the user is told it is used.
- **Creation is one shipped script, run with one approval.** It checks the git identity first, then:
  1. initialises `~/.scout/` with an allowlist `.gitignore`;
  2. makes the first commit;
  3. creates a private GitHub repository owned by the authenticated user, if `gh` is available;
  4. pushes;
  5. verifies the repository's visibility.
- **Existing installs** without a repository at `~/.scout/` are asked once, at the next foreground
  command.
- An **auto-push setting** (`userConfig`, off when unset). With it on, a detached process started after
  a successful commit pushes, so the end of the turn is not stalled. Every check runs right before each
  push:
  - each outgoing commit touches only scout's files;
  - the real push URL is the checked repository;
  - the repository is private and owned by the authenticated user.

  Otherwise the ask-first rule stands.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `onboarding`: the dialog gains the backup question; existing installs are asked once.
- `state-persistence`: the push rule gains the auto-push exception; repository creation is added.
- `user-settings`: adds the auto-push switch.

These come from `plugin-packaging`, so this change archives after it. `openspec validate` notes this as
info today.

## Impact

- New shipped script: `plugins/scout/bin/create-state-repo`, which is stdlib Python and calls `git`
  and `gh`.
- `on_stop.py` gains a detached push step with its own lock and failure records.
- `profile.json.state_backup: {choice, date}` only prevents asking twice. No hook trusts it, because
  commit consent is the repository's existence.
- README: the backup choices, what auto-push does and its conditions, restoring on a new machine.
  CHANGELOG.
- Maintainer: create `scout-state` at `~/.scout/` with the script.
