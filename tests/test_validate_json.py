"""PostToolUse JSON validation, tested against the state-validation spec."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from tests.support import HOOKS

import validate_json  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.state = os.path.join(self.home, ".scout")
        os.makedirs(self.state)
        self.env = {"HOME": self.home}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write(text)

    def check(self, file_path, tool="Write", cwd=None):
        payload = {"hook_event_name": "PostToolUse", "tool_name": tool, "cwd": cwd or self.home,
                   "tool_input": {"file_path": file_path}}
        return validate_json.check(payload, self.env)


class StateFiles(Base):
    def test_broken_state_json_is_reported_with_position(self):
        path = os.path.join(self.state, "state.json")
        self.write(path, '{\n  "items": [],\n}\n')
        code, message = self.check(path)
        self.assertEqual(code, 2)
        self.assertIn("state.json", message)
        self.assertRegex(message, r":3:1: ")

    def test_valid_profile_is_silent(self):
        path = os.path.join(self.state, "profile.json")
        self.write(path, json.dumps({"user": {}}))
        self.assertEqual(self.check(path), (0, ""))

    def test_edit_tool_is_checked_too(self):
        path = os.path.join(self.state, "state.json")
        self.write(path, "{")
        self.assertEqual(self.check(path, tool="Edit")[0], 2)

    def test_relative_path_resolved_against_cwd(self):
        self.write(os.path.join(self.state, "state.json"), "{")
        self.assertEqual(self.check("state.json", cwd=self.state)[0], 2)


class OnlyScoutState(Base):
    def test_json_elsewhere_is_ignored(self):
        path = os.path.join(self.tmp, "project", "package.json")
        self.write(path, "{")
        self.assertEqual(self.check(path), (0, ""))

    def test_dotdot_escape_is_outside(self):
        target = os.path.join(self.home, ".claude", "settings.json")
        self.write(target, "{")
        self.assertEqual(self.check(os.path.join(self.state, "..", ".claude", "settings.json")), (0, ""))

    def test_symlink_into_state_dir_is_checked(self):
        real = os.path.join(self.state, "state.json")
        self.write(real, "{")
        link = os.path.join(self.tmp, "link.json")
        os.symlink(real, link)
        self.assertEqual(self.check(link)[0], 2)

    def test_non_json_in_state_dir_is_ignored(self):
        path = os.path.join(self.state, "digest.md")
        self.write(path, "{ not json")
        self.assertEqual(self.check(path), (0, ""))

    def test_fifo_is_skipped_without_blocking(self):
        path = os.path.join(self.state, "state.json")
        os.mkfifo(path)
        started = time.monotonic()
        self.assertEqual(self.check(path), (0, ""))
        self.assertLess(time.monotonic() - started, 2)

    def test_state_dir_override(self):
        other = os.path.join(self.tmp, "elsewhere")
        path = os.path.join(other, "state.json")
        self.write(path, "{")
        self.env["SCOUT_STATE_DIR"] = other
        self.assertEqual(self.check(path)[0], 2)


class EntryPoint(Base):
    def test_main_exits_2_with_stderr_and_0_on_garbage(self):
        path = os.path.join(self.state, "state.json")
        self.write(path, "{")
        payload = json.dumps({"tool_name": "Write", "cwd": self.home, "tool_input": {"file_path": path}})
        env = {**os.environ, "HOME": self.home}
        proc = subprocess.run([sys.executable, os.path.join(HOOKS, "validate_json.py")], input=payload,
                              capture_output=True, text=True, env=env, timeout=10)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("state.json", proc.stderr)
        proc = subprocess.run([sys.executable, os.path.join(HOOKS, "validate_json.py")], input="garbage",
                              capture_output=True, text=True, env=env, timeout=10)
        self.assertEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
