# Design

## Context

Builds on `plugin-packaging`: `commit_state.py` (D5), the hook record (D6), two-question onboarding, and
`userConfig`. The maintainer's state sits in the shared config repository `~/.claude`, which is
private and whitelist-ignored, and already
carries `scout:` commits. That install must keep ask-first behaviour, and the dedicated-repository test
must say "not dedicated" for it.

## Goals / Non-Goals

**Goals:** a new user ends onboarding with their state under version control, if they want it. Auto-push
only where it cannot publish anything but scout state, and only to a private remote.

**Non-Goals:** hosts other than GitHub for repository creation and visibility checks. Users on another
host get a local repository and ask-first pushes. Migrating an existing state from a shared repository
into a dedicated one, which is documented as a manual step and not automated.

## Decisions

### D1. Creation is done by the model in the foreground, with the user watching
Creating a repository and a GitHub remote is outward-facing and happens once. It runs in the onboarding
conversation as Bash commands the user approves: `git init`, writing `.gitignore`, the first commit,
`gh repo create <name> --private --source <dir> --remote origin --push`, then `gh repo view --json
visibility`. These are not granted in `allowed-tools`, so each prompts, which is the intended
confirmation. The alternative, a hook doing it, was rejected because hooks cannot ask questions and the
user should see the repository name before it exists. The default name is `scout-state`, and the user
may change it in the question's free-text "Other".

### D2. Allowlist `.gitignore`
```
*
!.gitignore
!state.json
!digest.md
!profile.json
```
This keeps any future files in the state directory (caches, backups like `profile.json.bak`) out of a
pushed repository by construction, whatever later changes add.

### D3. The dedicated-repository test is in code, recomputed on every push
In `commit_state.py`: `rev-parse --show-toplevel` must equal the resolved state directory, and `ls-files`
must be a subset of `{.gitignore, state.json, digest.md, profile.json}`. It is recomputed every time
rather than recorded at onboarding, so a user who later adds files loses auto-push automatically.

### D4. Visibility
`gh repo view <owner/repo> --json visibility`, parsed from the upstream URL, cached for 24 h in the hook
record. Anything but `PRIVATE`, or any error, means no push. The user is told once per state change,
for example "auto-push inactive: remote visibility could not be verified".

### D5. Push from the hook
Plain `git push <remote> <branch>`, run with a 30 s timeout and without `--no-verify`, so the user's
pre-push hooks run, consistent with plugin-packaging's handling of pre-commit. No `--force`, no
refspec beyond the current branch. Failures go into the hook record, shown like commit failures. Before
pushing, the hook checks that every outgoing commit message starts with `scout:` (from `git log
@{u}..HEAD`). The check runs on the local ref with no fetch, so a remote ahead of local makes the push
fail, which is reported. It is never forced.

### D6. "No backup" is read from `profile.json`
`profile.json` is model-writable, so a prompt-injected model could flip the mode. Flipping to `none`
only stops commits, which is the safe direction. Flipping from `none` to `existing-repo` would start
committing into a repository the user declined. The hook therefore also keeps the last mode it saw in
its own record and, on a change away from `none`, makes no commit until a foreground command has shown
the user the change, by setting a "pending confirmation" flag that `status` and the next command
surface.

## Risks / Trade-offs

- [The hook pushes with the user's SSH or `gh` credentials, outside the sandbox] → limited by D3 (only
  scout files can be in the repository), D4 (private only), D5 (scout commits only, no force) and the
  default-off setting. This is the main item for the security review.
- [`gh` not authenticated, or a 2FA prompt] → `gh` is run non-interactively (`GH_PROMPT_DISABLED=1`), and
  a failure means no push and one message.
- [A nested repository inside a repository that tracks the same files] → not offered: when the state is
  already inside a repository, "create new" is not among the choices (spec).

## Migration Plan

The maintainer's install is inside `~/.claude`, so it records `use this repository` with a one-time
notice. No behaviour changes: it is not dedicated, so it stays ask-first.
