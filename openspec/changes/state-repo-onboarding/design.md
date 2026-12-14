# Design

## Context

Builds on `plugin-packaging`:
- commits only when `~/.scout/` is a repository's top level;
- repository checks with a config allowlist, isolated git, and the secret scan;
- the sequential `on_stop.py`;
- the hook record;
- onboarding in the foreground through `/scout:suggest`.

Commit consent is the repository existing. This change adds the means to create it, and the opt-in push.

## Goals / Non-Goals

**Goals:** a new user ends onboarding with a backed-up state if they want one. Auto-push only where it
cannot publish anything but scout state, and only to a private repository the user owns.

**Non-Goals:** hosts other than GitHub for creation and visibility. Users on another host get a local
repository and ask-first pushes, and the README explains adding a remote by hand.

## Decisions

### D1. One shipped script, one approval
`plugins/scout/bin/create-state-repo` (stdlib Python) does everything in order, stopping at the first
failure with a plain message:
1. Check `git config user.name`/`user.email`.
2. `git init` in `~/.scout/`, and write `.gitignore` (D2).
3. Make the first commit.
4. If `gh auth status` succeeds:
   - `gh repo create <user>/scout-state --private --source ~/.scout --remote origin --push`;
   - `gh repo view --json visibility,owner`, asserting `PRIVATE` and owner == `gh api user`.

Claude runs it as one Bash command, outside the sandbox because it writes `~/.scout/.git` and reaches
the network, so the user approves once. The default name is `scout-state`, shown in the option label.
"Other" allows a different name. The alternative, six separate commands, cost about six prompts.

### D2. Allowlist `.gitignore`
```
*
!.gitignore
!state.json
!digest.md
!profile.json
```
Anything added to `~/.scout/` later stays out of a pushed repository by construction.

### D3. The auto-push step
After a successful commit, `on_stop.py` starts a detached child (`start_new_session`) and returns. The
child takes `push.lock` in the plugin data directory and checks, in order:
1. The setting is on.
2. The repository checks from plugin-packaging D5.2 pass again.
3. `git log --name-only --format= @{u}..HEAD` lists only the four allowed paths.
4. `git remote get-url --push origin` equals `remote.origin.url`. The config allowlist already forbids
   `pushurl` and `insteadOf` in the repository. A global `insteadOf` in the user's own config can still
   rewrite the URL, so the resolved URL is what gets checked.
5. That URL parses to `owner/repo` on github.com.
6. `gh repo view` reports `PRIVATE`, and the owner equals the authenticated user. This is checked every
   time, with no cache.
7. `git push origin <branch>`, with no force and a 30 s timeout.

Every git call uses the isolated environment and `-c` options. A failure is recorded with an action. A
"cannot verify" or "not owned by you" result is told once per state change.

### D4. Existing installs
The policy checks at the start of each foreground command: if `profile.json` exists, `~/.scout/.git` is
absent and `profile.json.state_backup` is unset, ask once. The answer goes into `state_backup`, which
only stops the question from repeating and grants nothing.

## Risks / Trade-offs

- **The push uses the user's SSH or `gh` credentials outside the sandbox.** It is bounded by:
  - the allowlisted paths per outgoing commit;
  - the resolved push URL;
  - private plus owned-by-user, checked right before each push;
  - no force;
  - the default-off setting;
  - the repository checks that stop planted config.
- **A user's global `insteadOf` points somewhere else.** The resolved URL is checked, so a rewrite to a
  public or foreign repository fails the visibility or owner check.
- **`gh` prompts or 2FA.** `GH_PROMPT_DISABLED=1`, and a failure means no push and one message.

## Migration Plan

The maintainer, after `plugin-packaging`'s migration has moved state to `~/.scout/`, runs
`/scout:suggest`. The once-only question offers creation, and the script makes `scout-state`. Auto-push
stays off unless they turn it on.
