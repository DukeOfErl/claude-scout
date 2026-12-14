"""SessionStart hook, tested against the session-start-notice and user-settings specs.

Expected strings are copied from the spec scenarios, not from running the code.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from tests.support import HOOKS, PLUGIN

import session_start  # noqa: E402  (path set up by tests.support)

TODAY = datetime.date(2026, 12, 9)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text):
    return ANSI.sub("", text or "")


class Env:
    """A temporary HOME with a state dir, plugin data dir and plugin root."""

    def __init__(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.state = os.path.join(self.home, ".scout")
        self.data = os.path.join(self.tmp, "plugin-data")
        self.root = os.path.join(self.tmp, "plugin-root")
        os.makedirs(self.home)
        os.makedirs(self.data)
        os.makedirs(os.path.join(self.root, ".claude-plugin"))
        shutil.copy(os.path.join(PLUGIN, ".claude-plugin", "plugin.json"),
                    os.path.join(self.root, ".claude-plugin", "plugin.json"))
        self.env = {
            "HOME": self.home,
            "CLAUDE_PLUGIN_DATA": self.data,
            "CLAUDE_PLUGIN_ROOT": self.root,
        }

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_state(self, state=None, profile=None, raw_state=None):
        os.makedirs(self.state, exist_ok=True)
        if profile is not None:
            with open(os.path.join(self.state, "profile.json"), "w") as handle:
                json.dump(profile, handle)
        if raw_state is not None:
            with open(os.path.join(self.state, "state.json"), "w") as handle:
                handle.write(raw_state)
        elif state is not None:
            with open(os.path.join(self.state, "state.json"), "w") as handle:
                json.dump(state, handle)

    def record(self):
        path = os.path.join(self.data, "record.json")
        if not os.path.exists(path):
            return {}
        with open(path) as handle:
            return json.load(handle)

    def set_record(self, record):
        with open(os.path.join(self.data, "record.json"), "w") as handle:
            json.dump(record, handle)

    def run(self, source="startup", cwd=None, today=TODAY, extra_env=None):
        env = dict(self.env)
        env.update(extra_env or {})
        payload = {"hook_event_name": "SessionStart", "source": source, "cwd": cwd or self.home}
        return session_start.build(payload, env, today) or {}


def user_lines(output):
    return [line for line in plain(output.get("systemMessage")).split("\n") if line]


def context(output):
    return (output.get("hookSpecificOutput") or {}).get("additionalContext", "")


def shortlisted(n):
    return [{"id": f"item-{i}", "name": f"Item {i}", "status": "shortlisted", "class": "standard"}
            for i in range(n)]


PROFILE = {"user": {"learning_goals": ["x"]}, "sources": [], "projects": []}


class Base(unittest.TestCase):
    def setUp(self):
        self.e = Env()

    def tearDown(self):
        self.e.close()


class StartupOnly(Base):
    def test_silent_on_compact_resume_clear_fork(self):
        self.e.write_state(state={"items": shortlisted(3)}, profile=PROFILE)
        for source in ("compact", "resume", "clear", "fork"):
            self.assertEqual(self.e.run(source=source), {}, source)


class SetupHint(Base):
    def test_fresh_install_shows_setup_line_once_a_day_and_no_context(self):
        out = self.e.run()
        self.assertEqual(user_lines(out), ["Scout: installed. Run /scout:suggest to set up."])
        self.assertEqual(context(out), "")
        self.assertEqual(user_lines(self.e.run()), [])
        nxt = self.e.run(today=TODAY + datetime.timedelta(days=1))
        self.assertEqual(user_lines(nxt), ["Scout: installed. Run /scout:suggest to set up."])

    def test_state_dir_without_profile_counts_as_not_set_up(self):
        self.e.write_state(state={"items": shortlisted(2)})
        out = self.e.run()
        self.assertEqual(user_lines(out), ["Scout: installed. Run /scout:suggest to set up."])
        self.assertEqual(context(out), "")


class DueContext(Base):
    def test_refresh_due_when_last_checked_yesterday(self):
        self.e.write_state(state={"last_checked": "2026-12-08", "items": []}, profile=PROFILE)
        out = self.e.run()
        self.assertIn("refresh is due", context(out))
        self.assertEqual(user_lines(out), [])

    def test_refresh_not_due_when_checked_today(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        self.assertNotIn("refresh is due", context(self.e.run()))

    def test_suggestion_due_gives_days_setting_and_count(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-11-27",
                                  "items": shortlisted(16)}, profile=PROFILE)
        ctx = context(self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "7"}))
        self.assertIn("suggestion is due", ctx)
        self.assertRegex(ctx, r"\b12\b")
        self.assertRegex(ctx, r"\b7\b")
        self.assertRegex(ctx, r"\b16\b")

    def test_no_suggestion_due_inside_the_cap(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-12-06",
                                  "items": shortlisted(4)}, profile=PROFILE)
        ctx = context(self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "7"}))
        self.assertNotIn("suggestion is due", ctx)


class Silence(Base):
    def _active_days(self, days):
        self.e.set_record({"active_days": days, "first_eligible": "2026-11-01"})

    def test_items_eligible_none_offered_for_seven_active_days(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-11-20",
                                  "items": shortlisted(16)}, profile=PROFILE)
        # six earlier active days after the last suggestion, plus today's startup = 7
        self._active_days(["2026-11-21", "2026-11-23", "2026-11-25", "2026-11-28",
                           "2026-12-01", "2026-12-04"])
        out = self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "3"})
        self.assertIn("Scout warning: 16 items eligible, none offered for 7 active days. Run /scout:suggest.",
                      user_lines(out))

    def test_back_from_three_weeks_away_no_warning(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-11-18",
                                  "items": shortlisted(16)}, profile=PROFILE)
        self._active_days(["2026-11-19"])  # plus today = 2 active days in 3 weeks
        out = self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "3"})
        self.assertFalse(any("eligible" in line for line in user_lines(out)), user_lines(out))

    def test_threshold_is_twice_a_long_cadence(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-10-01",
                                  "items": shortlisted(2)}, profile=PROFILE)
        self._active_days([f"2026-11-{d:02d}" for d in range(1, 10)])  # 9 + today = 10 active days
        out = self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "14"})
        self.assertFalse(any("eligible" in line for line in user_lines(out)))  # threshold 28

    def test_counting_starts_at_first_eligible_day(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": shortlisted(5)}, profile=PROFILE)
        self.e.set_record({"active_days": [f"2026-11-{d:02d}" for d in range(1, 30)],
                           "first_eligible": "2026-12-08"})
        out = self.e.run()  # never suggested; eligible only since yesterday
        self.assertFalse(any("eligible" in line for line in user_lines(out)))

    def test_shown_once_a_day(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-11-20",
                                  "items": shortlisted(16)}, profile=PROFILE)
        self._active_days(["2026-11-21", "2026-11-23", "2026-11-25", "2026-11-28",
                           "2026-12-01", "2026-12-04"])
        env = {"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "3"}
        self.assertTrue(user_lines(self.e.run(extra_env=env)))
        self.assertEqual(user_lines(self.e.run(extra_env=env)), [])


class Persistence(Base):
    def test_failure_shown_at_every_startup_with_action(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        self.e.set_record({"persist_failure": {"since": "2026-12-03", "reason": "rebase in progress",
                                               "action": "Finish or abort the rebase; scout commits at the next turn."}})
        expected = ("Scout warning: state not committed since 2026-12-03 (rebase in progress). "
                    "Finish or abort the rebase; scout commits at the next turn.")
        self.assertIn(expected, user_lines(self.e.run()))
        self.assertIn(expected, user_lines(self.e.run()))


class UnreadableState(Base):
    def test_truncated_state_warns_with_last_good_commit_and_no_refresh_context(self):
        self.e.write_state(raw_state='{"items": [', profile=PROFILE)
        self.e.set_record({"last_commit": "abc1234"})
        out = self.e.run()
        lines = user_lines(out)
        self.assertTrue(any(line.startswith("Scout warning:") and "state.json" in line and "abc1234" in line
                            for line in lines), lines)
        self.assertNotIn("refresh is due", context(out))

    def test_symlink_in_place_of_state_is_unreadable(self):
        """Hooks never read state through a symlink (design D3, safe reads)."""
        self.e.write_state(profile=PROFILE)
        real = os.path.join(self.e.tmp, "elsewhere.json")
        with open(real, "w") as handle:
            json.dump({"last_checked": "2026-12-09", "items": []}, handle)
        os.symlink(real, os.path.join(self.e.state, "state.json"))
        out = self.e.run()
        self.assertTrue(any("state.json" in line and "cannot be read" in line for line in user_lines(out)))
        self.assertNotIn("refresh is due", context(out))

    def test_fifo_in_place_of_state_does_not_block(self):
        self.e.write_state(profile=PROFILE)
        os.mkfifo(os.path.join(self.e.state, "state.json"))
        started = time.monotonic()
        out = self.e.run()
        self.assertLess(time.monotonic() - started, 2)
        self.assertTrue(any("state.json" in line for line in user_lines(out)))
        self.assertNotIn("refresh is due", context(out))


class Leftovers(Base):
    def test_old_hook_and_old_skill_named_in_one_notice_and_nothing_written(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        claude = os.path.join(self.e.home, ".claude")
        os.makedirs(os.path.join(claude, "skills", "scout"))
        settings = {"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": 'bash "$HOME/.claude/scout/check-due.sh"'}]}]}}
        with open(os.path.join(claude, "settings.json"), "w") as handle:
            json.dump(settings, handle)
        with open(os.path.join(claude, "skills", "scout", "SKILL.md"), "w") as handle:
            handle.write("---\nname: scout\ndescription: old\n---\n")
        before = {p: os.stat(os.path.join(claude, p)).st_mtime_ns
                  for p in ("settings.json", "skills/scout/SKILL.md")}
        lines = [line for line in user_lines(self.e.run()) if "check-due.sh" in line or "skills/scout" in line]
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("check-due.sh", lines[0])
        self.assertIn("skills/scout", lines[0])
        self.assertIn("README", lines[0])
        self.assertTrue(lines[0].startswith("Scout warning:"))
        after = {p: os.stat(os.path.join(claude, p)).st_mtime_ns for p in before}
        self.assertEqual(before, after)


class Budget(Base):
    def test_five_notices_three_shown_then_overflow(self):
        self.e.write_state(raw_state="{", profile=PROFILE)  # unreadable state
        claude = os.path.join(self.e.home, ".claude")
        os.makedirs(os.path.join(claude, "skills", "scout"))
        with open(os.path.join(claude, "skills", "scout", "SKILL.md"), "w") as handle:
            handle.write("---\nname: scout\n---\n")
        self.e.set_record({
            "persist_failure": {"since": "2026-12-03", "reason": "index.lock held",
                                "action": "Close the other git process; scout retries at the next turn."},
            "pending_notices": [
                {"key": "x1", "rank": 3, "text": "Scout warning: gap one. Run /scout:status."},
                {"key": "x2", "rank": 3, "text": "Scout warning: gap two. Run /scout:status."},
            ],
        })
        lines = user_lines(self.e.run())
        self.assertEqual(len(lines), 4, lines)
        self.assertEqual(lines[3], "Scout: 2 more, see /scout:status")
        self.assertIn("not committed", lines[0])

    def test_every_line_follows_the_grammar(self):
        self.e.write_state(raw_state="{", profile=PROFILE)
        self.e.set_record({"persist_failure": {"since": "2026-12-03", "reason": "r", "action": "a"}})
        for line in user_lines(self.e.run()):
            self.assertRegex(line, r"^Scout( warning| refresh)?: ")


class ControlCharacters(Base):
    def test_escape_sequences_from_state_are_stripped(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        self.e.set_record({"persist_failure": {"since": "2026-12-03",
                                               "reason": "evil\x1b]52;c;ZXZpbA==\x07name\x1b[2J",
                                               "action": "Fix it."}})
        raw = self.e.run().get("systemMessage", "")
        visible = re.sub(r"\x1b\[(33|0)m", "", raw)  # scout's own colour codes are allowed
        self.assertNotIn("\x1b", visible)
        self.assertNotIn("\x07", visible)


class ProjectContext(Base):
    def _git_layout(self):
        main = os.path.join(self.e.tmp, "proj")
        os.makedirs(os.path.join(main, ".git", "worktrees", "wt"))
        with open(os.path.join(main, "CLAUDE.md"), "w") as handle:
            handle.write("# Proj\n\n## What this is\nA thing.\n")
        wt = os.path.join(self.e.tmp, "wt")
        os.makedirs(wt)
        with open(os.path.join(wt, ".git"), "w") as handle:
            handle.write(f"gitdir: {main}/.git/worktrees/wt\n")
        with open(os.path.join(main, ".git", "worktrees", "wt", "commondir"), "w") as handle:
            handle.write("../..\n")
        return main, wt

    def test_linked_worktree_resolves_to_main_checkout_without_git(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        main, wt = self._git_layout()
        out = self.e.run(cwd=wt, extra_env={"PATH": "/nonexistent"})
        ctx = context(out)
        self.assertIn(f"project {main}", ctx)
        self.assertRegex(ctx, r"summary hash [0-9a-f]{16}")

    def test_no_git_process_is_started(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        _main, wt = self._git_layout()
        bindir = os.path.join(self.e.tmp, "bin")
        os.makedirs(bindir)
        marker = os.path.join(self.e.tmp, "git-was-called")
        with open(os.path.join(bindir, "git"), "w") as handle:
            handle.write(f"#!/bin/sh\ntouch {marker}\n")
        os.chmod(os.path.join(bindir, "git"), 0o755)
        old = os.environ.get("PATH", "")
        os.environ["PATH"] = bindir + os.pathsep + old
        try:
            self.e.run(cwd=wt)
        finally:
            os.environ["PATH"] = old
        self.assertFalse(os.path.exists(marker))


class StateDirContext(Base):
    def test_non_default_state_dir_is_named_to_claude(self):
        other = os.path.join(self.e.tmp, "elsewhere")
        os.makedirs(other)
        with open(os.path.join(other, "profile.json"), "w") as handle:
            json.dump(PROFILE, handle)
        with open(os.path.join(other, "state.json"), "w") as handle:
            json.dump({"last_checked": "2026-12-09", "items": []}, handle)
        out = self.e.run(extra_env={"SCOUT_STATE_DIR": other})
        self.assertIn(other, context(out))


class Settings(Base):
    def _state(self, profile_days=None):
        profile = json.loads(json.dumps(PROFILE))
        if profile_days is not None:
            profile["user"]["min_days_between_suggestions"] = profile_days
        self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-12-04",
                                  "items": shortlisted(2)}, profile=profile)

    def test_profile_value_used_when_setting_unset(self):
        self._state(profile_days=3)
        out = self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": ""})
        self.assertIn("suggestion is due", context(out))  # 5 days >= 3
        self.assertTrue(any("3" in line and "settings" in line for line in user_lines(out)), user_lines(out))

    def test_setting_wins_and_mismatch_is_told(self):
        self._state(profile_days=3)
        out = self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "7"})
        self.assertNotIn("suggestion is due", context(out))  # 5 days < 7
        self.assertTrue(any("differ" in line for line in user_lines(out)), user_lines(out))

    def test_non_numeric_falls_back_to_seven_with_note(self):
        self._state()
        out = self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": "weekly"})
        self.assertNotIn("suggestion is due", context(out))  # 5 days < 7
        self.assertIn("fallback", context(out).lower())


class NewOptions(Base):
    def test_first_run_seeds_silently_then_new_option_announced_once(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        self.e.run()
        manifest = os.path.join(self.e.root, ".claude-plugin", "plugin.json")
        with open(manifest) as handle:
            data = json.load(handle)
        data["userConfig"]["brand_new"] = {"type": "boolean", "title": "Brand new",
                                           "description": "A new option."}
        with open(manifest, "w") as handle:
            json.dump(data, handle)
        lines = user_lines(self.e.run(today=TODAY + datetime.timedelta(days=1)))
        self.assertTrue(any("Brand new" in line for line in lines), lines)
        later = user_lines(self.e.run(today=TODAY + datetime.timedelta(days=2)))
        self.assertFalse(any("Brand new" in line for line in later))


class RobustToOddState(Base):
    """Code review 2026-12-14, findings 4-6: odd but parseable input must not silence the hook."""

    def test_items_of_the_wrong_type_still_show_warnings(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": None}, profile=PROFILE)
        self.e.set_record({"persist_failure": {"since": "2026-12-03", "reason": "r", "action": "a"}})
        self.assertTrue(any("not committed" in line for line in user_lines(self.e.run())))

    def test_settings_json_of_odd_shape_is_tolerated(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        os.makedirs(os.path.join(self.e.home, ".claude"))
        for odd in ([1, 2], {"hooks": [1]}, {"hooks": {"SessionStart": "x"}}):
            with open(os.path.join(self.e.home, ".claude", "settings.json"), "w") as handle:
                json.dump(odd, handle)
            self.e.run(today=TODAY)  # must not raise

    def test_infinite_or_nan_cadence_falls_back(self):
        for raw in ("inf", "nan", "1e999"):
            with self.subTest(raw=raw):
                self.e.write_state(state={"last_checked": "2026-12-09", "last_suggestion_date": "2026-12-04",
                                          "items": shortlisted(2)}, profile=PROFILE)
                out = self.e.run(extra_env={"CLAUDE_PLUGIN_OPTION_MIN_DAYS_BETWEEN_SUGGESTIONS": raw})
                self.assertIn("fallback", context(out).lower())
        profile = json.loads(json.dumps(PROFILE))
        with open(os.path.join(self.e.state, "profile.json"), "w") as handle:
            handle.write(json.dumps(profile)[:-1] + ', "x": 1}'.replace('"x": 1', '"user": {"min_days_between_suggestions": Infinity}'))
        self.assertIn("refresh", context(self.e.run()) + "refresh")  # does not raise

    def test_symlinked_claude_md_is_the_summary_source(self):
        self.e.write_state(state={"last_checked": "2026-12-09", "items": []}, profile=PROFILE)
        proj = os.path.join(self.e.tmp, "proj")
        os.makedirs(os.path.join(proj, ".git"))
        with open(os.path.join(proj, "AGENTS.md"), "w") as handle:
            handle.write("# Agents\n")
        with open(os.path.join(proj, "README.md"), "w") as handle:
            handle.write("# Readme\n")
        os.symlink("AGENTS.md", os.path.join(proj, "CLAUDE.md"))
        self.assertIn("summary source CLAUDE.md", context(self.e.run(cwd=proj)))


class MainEntryPoint(Base):
    def test_process_always_exits_zero_even_on_garbage_stdin(self):
        proc = subprocess.run([sys.executable, os.path.join(HOOKS, "session_start.py")],
                              input="not json", capture_output=True, text=True,
                              env={**os.environ, **self.e.env}, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)


class Timing(Base):
    def test_large_state_under_300ms(self):
        items = [{"id": f"i{i}", "name": f"Item {i}", "status": "watching", "class": "emerging",
                  "sources": [{"source": "ainews", "date": "2026-11-01"}] * 3,
                  "project_fit_notes": "x" * 200} for i in range(1400)]
        self.e.write_state(state={"last_checked": "2026-12-08", "items": items}, profile=PROFILE)
        size = os.path.getsize(os.path.join(self.e.state, "state.json"))
        self.assertGreater(size, 600_000)
        started = time.monotonic()
        self.e.run()
        self.assertLess(time.monotonic() - started, 0.3)


if __name__ == "__main__":
    unittest.main()
