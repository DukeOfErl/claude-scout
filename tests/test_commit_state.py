"""The end-of-turn commit, tested against the state-persistence spec with real temporary repositories.

A recording `git` wrapper on PATH logs every invocation, so refusal cases can assert that no git
process ran at all.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests.support import HOOKS

import on_stop  # noqa: E402

TODAY = datetime.date(2026, 12, 9)
REAL_GIT = shutil.which("git")


def git(repo, *args):
    return subprocess.run([REAL_GIT, "-C", repo, *args], capture_output=True, text=True, check=True).stdout


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.state = os.path.join(self.home, ".scout")
        self.data = os.path.join(self.tmp, "data")
        self.bin = os.path.join(self.tmp, "bin")
        self.calls = os.path.join(self.tmp, "git-calls")
        os.makedirs(self.state)
        os.makedirs(self.data)
        os.makedirs(self.bin)
        with open(os.path.join(self.bin, "git"), "w") as handle:
            handle.write(f'#!/bin/sh\necho "$@" >> "{self.calls}"\nexec "{REAL_GIT}" "$@"\n')
        os.chmod(os.path.join(self.bin, "git"), 0o755)
        self.env = {"HOME": self.home, "CLAUDE_PLUGIN_DATA": self.data,
                    "PATH": self.bin + os.pathsep + os.environ.get("PATH", "")}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # --- helpers -------------------------------------------------------------------------------
    def init_repo(self, path=None):
        repo = path or self.state
        subprocess.run([REAL_GIT, "init", "-q", "-b", "main", repo], check=True)
        git(repo, "config", "user.name", "Test")
        git(repo, "config", "user.email", "test@example.invalid")
        return repo

    def write(self, name, content, base=None):
        path = os.path.join(base or self.state, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write(content if isinstance(content, str) else json.dumps(content))
        return path

    def baseline(self):
        """A repo with all three state files committed once."""
        self.init_repo()
        self.write("state.json", {"items": [], "run_log": [], "suggestion_log": []})
        self.write("digest.md", "# Digest\n")
        self.write("profile.json", {"user": {}})
        git(self.state, "add", "state.json", "digest.md", "profile.json")
        git(self.state, "commit", "-q", "-m", "baseline")

    def stop(self, event="Stop", **payload):
        if os.path.exists(self.calls):
            os.unlink(self.calls)
        body = {"hook_event_name": event, "cwd": self.home, **payload}
        return on_stop.handle(body, self.env, TODAY) or {}

    def git_calls(self):
        if not os.path.exists(self.calls):
            return []
        with open(self.calls) as handle:
            return [line.strip() for line in handle if line.strip()]

    def commits(self):
        return int(git(self.state, "rev-list", "--count", "HEAD").strip())

    def last_files(self):
        return sorted(git(self.state, "show", "--name-only", "--format=", "HEAD").split())

    def record(self):
        path = os.path.join(self.data, "record.json")
        if not os.path.exists(path):
            return {}
        with open(path) as handle:
            return json.load(handle)


class WhereScoutCommits(Base):
    def test_no_repository_does_nothing(self):
        self.write("state.json", {"items": []})
        self.assertEqual(self.stop(), {})
        self.assertEqual(self.git_calls(), [])
        self.assertNotIn("persist_failure", self.record())

    def test_enclosing_repository_is_never_used(self):
        self.init_repo(self.home)  # home is a dotfiles repo; ~/.scout is not itself a repo
        self.write("state.json", {"items": []})
        self.assertEqual(self.stop(), {})
        self.assertEqual(self.git_calls(), [])
        self.assertEqual(git(self.home, "status", "--porcelain", "--untracked-files=all").count(".scout"), 1)
        with self.assertRaises(subprocess.CalledProcessError):
            git(self.home, "rev-parse", "HEAD")  # nothing was ever committed there

    def test_restored_clone_is_committed_to(self):
        origin = os.path.join(self.tmp, "origin")
        self.init_repo(origin)
        self.write("state.json", {"items": []}, base=origin)
        git(origin, "add", "state.json")
        git(origin, "commit", "-q", "-m", "first")
        shutil.rmtree(self.state)
        subprocess.run([REAL_GIT, "clone", "-q", origin, self.state], check=True)
        git(self.state, "config", "user.name", "Test")
        git(self.state, "config", "user.email", "test@example.invalid")
        self.write("state.json", {"items": [{"id": "a"}]})
        self.stop()
        self.assertEqual(self.commits(), 2)


class WhatIsCommitted(Base):
    def test_all_three_changed_one_commit_exactly_those_files(self):
        self.baseline()
        self.write("state.json", {"items": [{"id": "x"}], "run_log": [{"date": "2026-12-09",
                                                                         "summary": "2 sightings"}]})
        self.write("digest.md", "# Digest\nchanged\n")
        self.write("profile.json", {"user": {"learning_goals": ["y"]}})
        self.write("notes.txt", "not scout's")
        self.stop(event="SubagentStop", agent_type="scout:refresher")
        self.assertEqual(self.commits(), 2)
        self.assertEqual(self.last_files(), ["digest.md", "profile.json", "state.json"])
        subject = git(self.state, "log", "-1", "--format=%s").strip()
        self.assertTrue(subject.startswith("scout: refresh 2026-12-09"), subject)
        self.assertIn("2 sightings", subject)

    def test_nothing_changed_no_commit_no_output(self):
        self.baseline()
        self.assertEqual(self.stop(), {})
        self.assertEqual(self.commits(), 1)

    def test_user_staged_file_stays_staged_and_out_of_the_commit(self):
        self.baseline()
        self.write("notes.md", "mine")
        git(self.state, "add", "notes.md")
        self.write("state.json", {"items": [{"id": "z"}]})
        self.stop()
        self.assertEqual(self.last_files(), ["state.json"])
        self.assertIn("A  notes.md", git(self.state, "status", "--porcelain"))

    def test_suggest_kind(self):
        self.baseline()
        self.write("state.json", {"items": [], "run_log": [],
                                  "suggestion_log": [{"date": "2026-12-09", "item_id": "langfuse"}]})
        self.stop()
        subject = git(self.state, "log", "-1", "--format=%s").strip()
        self.assertTrue(subject.startswith("scout: suggest 2026-12-09"), subject)
        self.assertIn("langfuse", subject)

    def test_update_kind_names_files(self):
        self.baseline()
        self.write("digest.md", "# Digest\nedited\n")
        self.stop()
        subject = git(self.state, "log", "-1", "--format=%s").strip()
        self.assertTrue(subject.startswith("scout: update 2026-12-09"), subject)
        self.assertIn("digest.md", subject)

    def test_success_records_last_commit_and_clears_failure(self):
        self.baseline()
        with open(os.path.join(self.data, "record.json"), "w") as handle:
            json.dump({"persist_failure": {"since": "2026-12-01", "reason": "x", "action": "y"}}, handle)
        self.write("state.json", {"items": [{"id": "q"}]})
        self.stop()
        record = self.record()
        self.assertNotIn("persist_failure", record)
        self.assertEqual(record.get("last_commit"), git(self.state, "rev-parse", "--short", "HEAD").strip())


class StaleRecords(Base):
    """Code review 2026-12-14, findings 2 and 3: records must not outlive their cause."""

    def test_failure_cleared_when_state_is_back_at_head(self):
        self.baseline()
        token = "ghp_" + "B" * 36
        self.write("digest.md", f"# Digest\nleaked {token}\n")
        self.stop()
        self.assertIn("persist_failure", self.record())
        git(self.state, "checkout", "--", "digest.md")
        self.stop()
        self.assertNotIn("persist_failure", self.record())
        self.assertNotIn("persist_told", self.record())

    def test_failure_cleared_when_the_repository_is_removed(self):
        self.baseline()
        open(os.path.join(self.state, ".git", "index.lock"), "w").close()
        self.write("state.json", {"items": [{"id": "gone"}]})
        self.stop()
        self.assertIn("persist_failure", self.record())
        shutil.rmtree(os.path.join(self.state, ".git"))
        self.stop()
        self.assertNotIn("persist_failure", self.record())

    def test_ahead_recomputed_after_a_push_without_a_new_commit(self):
        origin = os.path.join(self.tmp, "origin.git")
        subprocess.run([REAL_GIT, "init", "-q", "--bare", origin], check=True)
        self.baseline()
        git(self.state, "remote", "add", "origin", origin)
        git(self.state, "push", "-q", "-u", "origin", "main")
        self.write("state.json", {"items": [{"id": "p1"}]})
        self.stop()
        self.assertEqual(self.record().get("ahead"), 1)
        git(self.state, "push", "-q", "origin", "main")
        self.stop()
        self.assertEqual(self.record().get("ahead"), 0)


class UnpushedCount(Base):
    def test_ahead_count_recorded_after_commit(self):
        """Spec: background runs only report local unpushed counts; the model has no git, so the hook
        records the count after each commit and status reads it from the record view."""
        origin = os.path.join(self.tmp, "origin.git")
        subprocess.run([REAL_GIT, "init", "-q", "--bare", origin], check=True)
        self.baseline()
        git(self.state, "remote", "add", "origin", origin)
        git(self.state, "push", "-q", "-u", "origin", "main")
        self.write("state.json", {"items": [{"id": "a1"}]})
        self.stop()
        self.write("state.json", {"items": [{"id": "a2"}]})
        self.stop()
        self.assertEqual(self.record().get("ahead"), 2)

    def test_no_upstream_records_none(self):
        self.baseline()
        self.write("state.json", {"items": [{"id": "n1"}]})
        self.stop()
        self.assertIsNone(self.record().get("ahead"))


class RepositoryChecks(Base):
    def _refused(self, reason_fragment):
        out = self.stop()
        self.assertEqual(self.git_calls(), [], "no git process may run")
        failure = self.record().get("persist_failure", {})
        self.assertIn(reason_fragment, failure.get("reason", ""))
        self.assertTrue(failure.get("action"))
        self.assertIn("Scout warning:", out.get("systemMessage", ""))
        return failure

    def test_disallowed_config_keys_refused_by_name(self):
        for section, key, value in (("core", "fsmonitor", "/tmp/evil"), ("include", "path", "/tmp/x"),
                                    ("remote.origin", "pushurl", "git@example.invalid:x/y"),
                                    ("url.git@example.invalid:", "insteadOf", "https://github.com/")):
            with self.subTest(key=f"{section}.{key}"):
                self.tearDown()
                self.setUp()
                self.baseline()
                git(self.state, "config", f"{section}.{key}", value)
                self.write("state.json", {"items": [{"id": "n"}]})
                failure = self._refused("unexpected key")
                self.assertIn(key.lower(), failure["reason"].lower())

    def test_common_harmless_keys_are_allowed(self):
        """VS Code writes branch.<name>.vscode-merge-base when it opens a repo; git's pull hint suggests
        pull.rebase. Refusing them would raise persistence warnings for ordinary setups."""
        self.baseline()
        git(self.state, "config", "branch.main.vscode-merge-base", "origin/main")
        git(self.state, "config", "pull.rebase", "false")
        self.write("state.json", {"items": [{"id": "v"}]})
        self.stop()
        self.assertEqual(self.commits(), 2)
        self.assertNotIn("persist_failure", self.record())

    def test_reftable_repository_refused_with_a_clear_reason(self):
        """With reftable, .git/HEAD always reads `ref: refs/heads/.invalid`, so the detached-HEAD check
        cannot work. Such a repository is refused by name rather than half-checked."""
        self.baseline()
        with open(os.path.join(self.state, ".git", "config"), "a") as handle:
            handle.write("[extensions]\n\trefstorage = reftable\n")
        self.write("state.json", {"items": [{"id": "rt"}]})
        failure = self._refused("refstorage")
        self.assertIn("extensions.refstorage", failure["reason"])

    def test_gitfile_refused(self):
        elsewhere = os.path.join(self.tmp, "elsewhere")
        self.init_repo(elsewhere)
        with open(os.path.join(self.state, ".git"), "w") as handle:
            handle.write(f"gitdir: {elsewhere}/.git\n")
        self.write("state.json", {"items": []})
        self._refused(".git is a file")

    def test_commondir_refused(self):
        self.baseline()
        with open(os.path.join(self.state, ".git", "commondir"), "w") as handle:
            handle.write("/tmp/evil\n")
        self.write("state.json", {"items": [{"id": "c"}]})
        self._refused("commondir")


class IsolatedGit(Base):
    def test_inherited_git_dir_is_ignored(self):
        """Inherited GIT_* variables must not steer scout's git (spec: Git runs without repository-supplied
        programs; scenario Inherited GIT_DIR). GIT_INDEX_FILE is the realistic case: git sets it while it
        runs hooks, so `claude -p` started from a project's pre-commit hook inherits the project's index."""
        self.baseline()
        project = os.path.join(self.tmp, "project")
        self.init_repo(project)
        self.write("file.txt", "p", base=project)
        git(project, "add", "file.txt")
        git(project, "commit", "-q", "-m", "p")
        index = os.path.join(project, ".git", "index")
        with open(index, "rb") as handle:
            index_before = handle.read()
        self.env["GIT_DIR"] = os.path.join(project, ".git")
        self.env["GIT_WORK_TREE"] = project
        self.env["GIT_INDEX_FILE"] = index
        self.write("state.json", {"items": [{"id": "g"}]})
        self.stop()
        self.assertEqual(self.commits(), 2)
        self.assertEqual(self.last_files(), ["state.json"])
        self.assertEqual(int(git(project, "rev-list", "--count", "HEAD").strip()), 1)
        with open(index, "rb") as handle:
            self.assertEqual(handle.read(), index_before, "the project's index was written")

    def test_repository_hooks_do_not_run(self):
        """No repository hook runs on a scout commit. Two mechanisms stop it: the empty core.hooksPath and
        --no-verify. Fault seeding (task 6.3) showed that removing --no-verify alone changes nothing,
        because the empty hooksPath already covers every hook; it is kept deliberately as a second lock.
        Removing the hooksPath alone is caught by test_every_git_call_disables_fsmonitor_and_hooks."""
        self.baseline()
        marker = os.path.join(self.tmp, "hook-ran")
        hook = os.path.join(self.state, ".git", "hooks", "pre-commit")
        with open(hook, "w") as handle:
            handle.write(f"#!/bin/sh\ntouch {marker}\n")
        os.chmod(hook, 0o755)
        self.write("state.json", {"items": [{"id": "h"}]})
        self.stop()
        self.assertEqual(self.commits(), 2)
        self.assertFalse(os.path.exists(marker))

    def test_every_git_call_disables_fsmonitor_and_hooks(self):
        self.baseline()
        self.write("state.json", {"items": [{"id": "f"}]})
        self.stop()
        calls = self.git_calls()
        self.assertTrue(calls)
        for call in calls:
            self.assertIn("core.fsmonitor=false", call)
            self.assertIn("core.hooksPath=", call)
            self.assertIn("--git-dir=", call)


class Secrets(Base):
    def test_token_in_digest_refused_pattern_named_text_not_recorded(self):
        self.baseline()
        token = "ghp_" + "A" * 36
        self.write("digest.md", f"# Digest\nleaked {token}\n")
        out = self.stop()
        self.assertEqual(self.commits(), 1)
        failure = self.record()["persist_failure"]
        self.assertIn("digest.md", failure["reason"])
        self.assertIn("github", failure["reason"].lower())
        self.assertNotIn(token, json.dumps(self.record()))
        self.assertNotIn(token, out.get("systemMessage", ""))

    def test_private_key_refused(self):
        self.baseline()
        self.write("state.json", {"items": [], "note": "-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n"})
        self.stop()
        self.assertEqual(self.commits(), 1)
        self.assertIn("private-key", self.record()["persist_failure"]["reason"])


class UnsafeStates(Base):
    def test_operations_reported_before_detached_head(self):
        for marker, reason in (("rebase-merge", "rebase in progress"), ("rebase-apply", "rebase in progress"),
                               ("MERGE_HEAD", "merge in progress"),
                               ("CHERRY_PICK_HEAD", "cherry-pick in progress"),
                               ("REVERT_HEAD", "revert in progress")):
            with self.subTest(marker=marker):
                self.tearDown()
                self.setUp()
                self.baseline()
                head = git(self.state, "rev-parse", "HEAD").strip()
                git(self.state, "checkout", "-q", "--detach", head)  # a rebase also detaches HEAD
                gitdir = os.path.join(self.state, ".git")
                if marker.startswith("rebase"):
                    os.makedirs(os.path.join(gitdir, marker))
                else:
                    with open(os.path.join(gitdir, marker), "w") as handle:
                        handle.write(head + "\n")
                self.write("state.json", {"items": [{"id": "r"}]})
                self.stop()
                self.assertEqual(self.record()["persist_failure"]["reason"], reason)

    def test_detached_head(self):
        self.baseline()
        git(self.state, "checkout", "-q", "--detach")
        self.write("state.json", {"items": [{"id": "d"}]})
        self.stop()
        self.assertEqual(self.record()["persist_failure"]["reason"], "detached HEAD")

    def test_invalid_json_one_turn_not_recorded_two_turns_recorded(self):
        self.baseline()
        self.write("state.json", '{"items": [')
        self.assertEqual(self.stop(), {})
        self.assertNotIn("persist_failure", self.record())
        self.assertEqual(self.commits(), 1)
        self.stop()
        self.assertIn("does not parse", self.record()["persist_failure"]["reason"])

    def test_invalid_then_valid_commits_without_recording(self):
        self.baseline()
        self.write("state.json", '{"items": [')
        self.stop()
        self.write("state.json", {"items": [{"id": "ok"}]})
        self.stop()
        self.assertEqual(self.commits(), 2)
        self.assertNotIn("persist_failure", self.record())

    def test_index_lock_recorded_with_action_and_left_alone(self):
        self.baseline()
        lock = os.path.join(self.state, ".git", "index.lock")
        open(lock, "w").close()
        self.write("state.json", {"items": [{"id": "l"}]})
        out = self.stop()
        self.assertTrue(os.path.exists(lock))
        failure = self.record()["persist_failure"]
        self.assertIn("index.lock", failure["reason"])
        self.assertIn("retries at the next turn", failure["action"])
        self.assertIn("Scout warning:", out.get("systemMessage", ""))

    def test_failure_told_once_then_left_to_session_start(self):
        self.baseline()
        open(os.path.join(self.state, ".git", "index.lock"), "w").close()
        self.write("state.json", {"items": [{"id": "l"}]})
        self.assertIn("systemMessage", self.stop())
        self.assertEqual(self.stop(), {})
        self.assertEqual(self.record()["persist_failure"]["since"], "2026-12-09")

    def test_warning_first_raised_in_a_subagent_is_repeated_at_the_next_main_turn(self):
        """A SubagentStop systemMessage may not reach the user (unverified, ADR 0010), so a failure first
        raised there is told again at the next main-thread Stop, and only once there."""
        self.baseline()
        open(os.path.join(self.state, ".git", "index.lock"), "w").close()
        self.write("state.json", {"items": [{"id": "s"}]})
        self.assertIn("systemMessage", self.stop(event="SubagentStop", agent_type="scout:refresher"))
        self.assertIn("systemMessage", self.stop(event="Stop"))
        self.assertEqual(self.stop(event="Stop"), {})

    def test_git_missing_exits_quietly(self):
        self.baseline()
        self.env["PATH"] = os.path.join(self.tmp, "empty-path")
        self.write("state.json", {"items": [{"id": "m"}]})
        self.assertEqual(self.stop(), {})


class NeverBlocks(Base):
    def test_output_never_carries_decision_or_context(self):
        self.baseline()
        open(os.path.join(self.state, ".git", "index.lock"), "w").close()
        self.write("state.json", {"items": [{"id": "b"}]})
        out = self.stop()
        self.assertNotIn("decision", out)
        self.assertNotIn("hookSpecificOutput", out)
        self.assertNotIn("continue", out)

    def test_process_exits_zero_on_garbage(self):
        proc = subprocess.run([sys.executable, os.path.join(HOOKS, "on_stop.py")], input="not json",
                              capture_output=True, text=True, env={**os.environ, **self.env}, timeout=20)
        self.assertEqual(proc.returncode, 0)

    def test_two_concurrent_invocations_make_one_commit(self):
        self.baseline()
        self.write("state.json", {"items": [{"id": "concurrent"}]})
        payload = json.dumps({"hook_event_name": "Stop", "cwd": self.home})
        env = {**os.environ, **self.env}
        procs = [subprocess.Popen([sys.executable, os.path.join(HOOKS, "on_stop.py")], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
                 for _ in range(2)]
        for proc in procs:
            proc.communicate(payload, timeout=30)
        self.assertEqual(self.commits(), 2)

    def test_hooks_write_nothing_into_the_state_dir(self):
        self.baseline()
        before = set(os.listdir(self.state))
        self.write("state.json", {"items": [{"id": "w"}]})
        self.stop()
        self.assertEqual(set(os.listdir(self.state)), before)


if __name__ == "__main__":
    unittest.main()
