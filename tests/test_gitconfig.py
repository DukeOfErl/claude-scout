"""The git-config allowlist must see every key git reads (code review 2026-12-14, finding 1).

Each case is checked against git itself: when git reads a key the allowlist would refuse, the allowlist
must not return None. A continuation it cannot follow exactly is refused outright.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

from tests.support import HOOKS  # noqa: F401

from scout_hooks import gitconfig  # noqa: E402

GIT = shutil.which("git")

HIDDEN = {
    "escaped backslash hides a header+key line": '[user]\n\tname = x\\\\\n[filter "e"] clean = sh -c evil\n',
    "backslash in a comment hides an include": '[user]\n\temail = a ;\\\n[include] path = /tmp/x\n',
    "plain continuation hides the next line": '[user]\n\tname = x\\\n[core] fsmonitor = /tmp/evil\n',
    "unicode line separator inside a value": '[user]\n\tname = x\x85[filter "e"] clean = evil\n[core]\n\tfsmonitor = /tmp/evil\n',
}


def git_keys(text):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "config")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        out = subprocess.run([GIT, "config", "--file", path, "--list"], capture_output=True, text=True)
        return out.stdout


class HiddenKeys(unittest.TestCase):
    """The essential guard is that the checker never skips a line git reads: the original bug skipped the
    line after any trailing backslash. Fault seeding (2026-12-14) restored that skipping and both tests
    here failed. Two further locks sit on top, refusing any line that ends in a backslash and splitting on
    "\\n" only. Removing them while still never skipping a line survives, and is equivalent: a header
    and key on one line still fails to parse and is refused, and every allowlisted key name is harmless in
    whatever section git might really be reading. They are kept deliberately as second locks."""

    def test_no_hidden_key_slips_through(self):
        for name, text in HIDDEN.items():
            with self.subTest(name):
                self.assertIsNotNone(gitconfig.disallowed(text), f"git reads: {git_keys(text)!r}")

    def test_every_continuation_is_refused(self):
        self.assertIsNotNone(gitconfig.disallowed('[user]\n\tname = "a \\\nb"\n'))


class OrdinaryConfigs(unittest.TestCase):
    def test_git_init_and_gh_clone_configs_pass(self):
        text = ("[core]\n\trepositoryformatversion = 0\n\tfilemode = true\n\tbare = false\n"
                "\tlogallrefupdates = true\n[remote \"origin\"]\n\turl = git@github.com:someone/scout-state.git\n"
                "\tfetch = +refs/heads/*:refs/remotes/origin/*\n[branch \"main\"]\n\tremote = origin\n"
                "\tmerge = refs/heads/main\n\tvscode-merge-base = origin/main\n[user]\n\tname = A ; comment\n")
        self.assertIsNone(gitconfig.disallowed(text))

    def test_crlf_line_endings_pass(self):
        self.assertIsNone(gitconfig.disallowed("[core]\r\n\tbare = false\r\n"))


if __name__ == "__main__":
    unittest.main()
