# Tasks

Branch: `feat/state-repo-onboarding` off `main` after `plugin-packaging` (and ideally `run-tldr`) is
merged. Archive after `plugin-packaging`: the MODIFIED deltas need its specs.

## 1. Repository creation script

- [ ] 1.1 Write tests with a temp `HOME`, a fake `gh` on `PATH`, and a local bare repository standing in for GitHub:
  - git identity missing → nothing created, the two commands named;
  - no `gh` → local repository only, with the "local only" message;
  - `gh` authenticated → `repo create --private` called with the user's name, then the visibility and owner asserted;
  - the `.gitignore` is exactly D2;
  - `ls-files` after the first commit is the three state files and `.gitignore`;
  - an existing `~/.scout/.git` → the script refuses.

  Verify: the tests fail against a stub.
- [ ] 1.2 Implement `bin/create-state-repo` (D1, D2). Verify: 1.1 passes, and `claude plugin validate --strict` passes.

## 2. Auto-push

- [ ] 2.1 Write tests with temp repositories and a fake `gh`:
  - setting unset → no push;
  - all checks pass → push to the local bare remote;
  - an outgoing commit that added and later removed `x.txt` → no push;
  - `gh` says `PUBLIC`, or `INTERNAL`, or an organisation owner, or errors → no push, one message;
  - a global `insteadOf` rewriting to a foreign URL → no push;
  - a push rejected → recorded;
  - `on_stop.py` returns before the child finishes (a fake slow push);
  - no `--force` in any recorded argv;
  - two children → one push (lock).

  Verify: the tests fail against a stub.
- [ ] 2.2 Implement the detached push step (D3) and add the `userConfig` option `auto_push`, with no manifest default. Verify: 2.1 passes.
- [ ] 2.3 Seed faults into a **copy** with the `fault-seeding` skill: accept `INTERNAL` as private, skip the per-commit path check, check `remote.origin.url` instead of the resolved push URL, push from within `on_stop.py` synchronously. Verify: each is caught by a named test.

## 3. Onboarding and existing installs

- [ ] 3.1 Policy:
  - the three-question dialog with the two backup choices and their wording per `gh` state;
  - the one-command creation;
  - the "existing repository is used" notice;
  - the once-only question for existing installs (D4);
  - the pointer to the auto-push setting after creation.

  Verify: under `--plugin-dir` with scratch `HOME`/`SCOUT_STATE_DIR`, onboarding with "create" asks for exactly one approval and leaves a repository whose `ls-files` is the three files and `.gitignore`.
- [ ] 3.2 Live check against GitHub, run once by the maintainer and not in CI: create `scout-state-test` through the flow, confirm PRIVATE, turn on auto-push, make a refresh, and see the push. Delete the test repository afterwards. Verify: the push is on GitHub, and the record shows the checks passing.

## 4. Docs

- [ ] 4.1 README: the backup choices, what auto-push does and its conditions, restoring on a new machine by cloning into `~/.scout/`, adding a non-GitHub remote by hand. ADR 0100: commit consent is the repository's existence, and auto-push is checked at push time. CHANGELOG. Verify: the maintainer's migration (design) runs as written.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after `plugin-packaging`.
- After `plugin-packaging`, `run-tldr` and `state-repo-onboarding` merge: set version `0.2.0`, tag and release.
