"""Every fixture must be synthetic: real scout state never enters the repository.

A JSON fixture carries a top-level `"synthetic": true`; any other fixture contains the marker
`synthetic-fixture`. No fixture may name a path under the home directory of whoever runs the tests.
"""
import json
import os
import unittest

from tests.support import FIXTURES

MARKER = "synthetic-fixture"


def fixture_problems(root):
    problems = []
    home = os.path.expanduser("~")
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            with open(path, encoding="utf-8", errors="replace") as handle:
                text = handle.read()
            if name.endswith(".json"):
                try:
                    data = json.loads(text)
                except ValueError:
                    data = None
                if not (isinstance(data, dict) and data.get("synthetic") is True):
                    problems.append(f"{rel}: JSON fixture lacks \"synthetic\": true")
            elif MARKER not in text:
                problems.append(f"{rel}: fixture lacks the marker {MARKER!r}")
            if home and home != "/" and home in text:
                problems.append(f"{rel}: names a path under the current user's home directory")
    return problems


class FixturesAreSynthetic(unittest.TestCase):
    def test_every_fixture_is_marked_and_impersonal(self):
        self.assertEqual(fixture_problems(FIXTURES), [])

    def test_the_check_can_fail(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "real.json"), "w") as handle:
                json.dump({"items": []}, handle)
            with open(os.path.join(tmp, "page.html"), "w") as handle:
                handle.write("<p>%s/.scout/state.json</p>" % os.path.expanduser("~"))
            problems = fixture_problems(tmp)
        self.assertEqual(len(problems), 3, problems)


if __name__ == "__main__":
    unittest.main()
