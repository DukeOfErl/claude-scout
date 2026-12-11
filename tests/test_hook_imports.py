"""Hook entry points exit 0 quietly when a module they need is missing (validator finding 4): native
Windows has no fcntl, and a hook that fails at import would print an error at every turn."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

from tests.support import HOOKS


class MissingModule(unittest.TestCase):
    def test_each_entry_point_exits_zero_without_fcntl(self):
        """validate_json never needs fcntl; its guard is defensive, so removing it is not caught here."""
        with tempfile.TemporaryDirectory() as tmp:
            # fcntl may be compiled into the interpreter, so a file on PYTHONPATH cannot shadow it;
            # a None entry in sys.modules makes `import fcntl` raise ImportError either way.
            with open(os.path.join(tmp, "sitecustomize.py"), "w") as handle:
                handle.write("import sys\nsys.modules['fcntl'] = None\n")
            # A state repository and a profile make each hook reach the code that needs fcntl (the
            # record); without them on_stop returns before importing anything that is missing.
            os.makedirs(os.path.join(tmp, ".scout", ".git"))
            with open(os.path.join(tmp, ".scout", "profile.json"), "w") as handle:
                handle.write("{}")
            env = {**os.environ, "PYTHONPATH": tmp, "HOME": tmp, "CLAUDE_PLUGIN_DATA": tmp}
            payload = json.dumps({"source": "startup", "hook_event_name": "Stop", "cwd": tmp,
                                  "tool_input": {"file_path": os.path.join(tmp, ".scout", "state.json")}})
            for script in ("session_start.py", "on_stop.py", "validate_json.py"):
                with self.subTest(script=script):
                    proc = subprocess.run([sys.executable, os.path.join(HOOKS, script)], input=payload,
                                          capture_output=True, text=True, env=env, timeout=20)
                    self.assertEqual(proc.returncode, 0)
                    self.assertEqual(proc.stdout, "")
                    self.assertEqual(proc.stderr, "")

    def test_the_block_really_hides_fcntl(self):
        """Guards the test above: without this, a shadow that fails to apply passes it vacuously."""
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "sitecustomize.py"), "w") as handle:
                handle.write("import sys\nsys.modules['fcntl'] = None\n")
            proc = subprocess.run([sys.executable, "-c", "import fcntl"], capture_output=True, text=True,
                                  env={**os.environ, "PYTHONPATH": tmp}, timeout=10)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("import of fcntl halted", proc.stderr)


if __name__ == "__main__":
    unittest.main()
