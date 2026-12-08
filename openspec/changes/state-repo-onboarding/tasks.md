# Tasks

Branch: `feat/state-repo-onboarding` off `main` after `plugin-packaging` (and ideally `run-tldr`) is merged.
Archive after `plugin-packaging`: the MODIFIED deltas need its specs.

## 1. Commit-hook extensions

- [ ] 1.1 Write tests with temp repos and a fake `gh` on `PATH`: mode `none` → no commit inside a repository; mode change away from `none` → pending confirmation, no commit; dedicated test true and false (extra tracked file, top level above state dir, the `~/.claude` layout); auto-push off → no push; on and all conditions → push to a local bare remote; non-scout commit ahead → no push; `gh` missing / not `PRIVATE` / error → no push with one message; push rejected → recorded; never `--force` (assert on the recorded argv). Verify: the tests fail against a stub.
- [ ] 1.2 Implement D3–D6 in `commit_state.py` and add the `userConfig` option `auto_push` (boolean, default off). Verify: 1.1 passes, and `claude plugin validate --strict` passes.
- [ ] 1.3 Seed faults into a **copy** with the `fault-seeding` skill: accept `INTERNAL` visibility as private, skip the outgoing-commit check, skip the subset test in the dedicated check. Verify: each is caught by a named test.

## 2. Onboarding and existing installs

- [ ] 2.1 Policy: the three-question dialog with backup choices depending on where the state lives; repository creation steps per D1 with the allowlist `.gitignore` (D2); record `profile.json.state_backup`; the once-only ask or notice for existing installs. Verify: under `--plugin-dir` with a scratch `CLAUDE_CONFIG_DIR` and no repository, onboarding with "create" produces a repository whose `ls-files` is exactly the three state files and `.gitignore`. With `gh` mocked missing, only local creation happens.
- [ ] 2.2 Live check against GitHub, run once by the maintainer and not in CI: create `scout-state-test` via the flow, confirm `gh repo view` reports PRIVATE, turn auto-push on, make a refresh, and see the push. Delete the test repository afterwards. Verify: the push appears on GitHub, and the hook record shows the visibility check.

## 3. Docs

- [ ] 3.1 README: the backup choices, what auto-push does and its conditions, never public, moving from a shared to a dedicated repository by hand. ADR 0090: auto-push only for dedicated private repositories. CHANGELOG. Verify: the maintainer's install shows the one-time notice and stays ask-first.

## Workflow follow-up

- Three review agents plus `/code-review` before merge; archive after `plugin-packaging`.
- After 1, 2 and 5 merge: tag and release 0.2.0.
