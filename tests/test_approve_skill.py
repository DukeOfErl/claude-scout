"""PreToolUse self-approval (scout-commands spec: the plugin approves only its own two model-invoked
commands). Anything but an exact match must make no decision at all."""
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
    def test_exactly_refresh_and_suggest_are_allowed(self):
        for skill in ("scout:refresh", "scout:suggest"):
            out = decide(skill)
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "allow", skill)
            self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PreToolUse")

    def test_everything_else_gets_no_decision(self):
        for skill in ("scout:status", "scout:refresher", "scout:refresh ", "Scout:refresh", "other:refresh",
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
    def test_prints_the_policy_file_exactly(self):
        out = subprocess.run([sys.executable, os.path.join(PLUGIN, "bin", "show-policy")],
                             capture_output=True, text=True, timeout=10)
        with open(os.path.join(PLUGIN, "policy.md"), encoding="utf-8") as handle:
            self.assertEqual(out.stdout, handle.read())
        self.assertIn("## `/scout:refresh`", out.stdout)


if __name__ == "__main__":
    unittest.main()
