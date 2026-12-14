"""PreToolUse self-approval (scout-commands spec: the plugin approves only its own three commands when
Claude invokes them). Anything but an exact match must make no decision at all."""
import json
import os
import subprocess
import sys
import unittest

from tests.support import HOOKS, PLUGIN

import approve_skill  # noqa: E402


def decide(skill, tool="Skill"):
    return approve_skill.decide({"hook_event_name": "PreToolUse", "tool_name": tool,
                                 "tool_input": {"skill": skill}})


class Approval(unittest.TestCase):
    def test_exactly_refresh_suggest_and_status_are_allowed(self):
        for skill in ("scout:refresh", "scout:suggest", "scout:status"):
            out = decide(skill)
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "allow", skill)
            self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PreToolUse")

    def test_everything_else_gets_no_decision(self):
        for skill in ("scout:statuses", "scout:refresher", "scout:refresh ", "Scout:refresh", "other:refresh",
                      "scout:suggest-evil", "refresh", "", None, 42):
            self.assertEqual(decide(skill), {}, repr(skill))

    def test_other_tools_get_no_decision(self):
        self.assertEqual(decide("scout:refresh", tool="Bash"), {})

    def test_never_denies(self):
        self.assertNotIn("deny", json.dumps(decide("evil")))


class EntryPoint(unittest.TestCase):
    def run_hook(self, text):
        return subprocess.run([sys.executable, os.path.join(HOOKS, "approve_skill.py")], input=text,
                              capture_output=True, text=True, timeout=10)

    def test_allow_printed_and_garbage_ignored(self):
        proc = self.run_hook(json.dumps({"tool_name": "Skill", "tool_input": {"skill": "scout:refresh"}}))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"], "allow")
        proc = self.run_hook("garbage")
        self.assertEqual((proc.returncode, proc.stdout), (0, ""))


class ShowPolicy(unittest.TestCase):
    """scripts/show-policy prints the shared policy plus one command's section, then the session facts a fork
    would otherwise miss (skill review findings 3 and 12)."""

    def show(self, *args, cwd=None, env=None):
        return subprocess.run([sys.executable, os.path.join(PLUGIN, "scripts", "show-policy"), *args],
                              capture_output=True, text=True, timeout=10, cwd=cwd,
                              env={**os.environ, **(env or {})}).stdout

    def test_one_command_section_plus_shared_sections(self):
        out = self.show("refresh")
        self.assertIn("## `/scout:refresh`", out)
        self.assertNotIn("## `/scout:suggest`", out)
        self.assertNotIn("## `/scout:status`", out)
        self.assertIn("## Sources", out)
        self.assertIn("## Profile maintenance", out)

    def test_unknown_or_missing_command_prints_the_whole_policy(self):
        with open(os.path.join(PLUGIN, "policy.md"), encoding="utf-8") as handle:
            whole = handle.read()
        for args in ((), ("bogus",)):
            self.assertTrue(self.show(*args).startswith(whole), args)

    def test_session_facts_name_the_project_and_state_dir(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "proj", ".git"))
            with open(os.path.join(tmp, "proj", "README.md"), "w") as handle:
                handle.write("# Proj\n")
            out = self.show("status", cwd=os.path.join(tmp, "proj"),
                            env={"SCOUT_STATE_DIR": os.path.join(tmp, "st")})
        facts = out[out.index("## Session facts"):]
        self.assertIn(f"Scout: project {os.path.realpath(os.path.join(tmp, 'proj'))}", facts)
        self.assertRegex(facts, r"summary hash [0-9a-f]{16}")
        self.assertIn(os.path.join(tmp, "st"), facts)


if __name__ == "__main__":
    unittest.main()
