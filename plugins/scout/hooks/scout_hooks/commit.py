"""Commit scout's state at the end of a turn (state-persistence spec, design D5).

Scout commits only when the state directory is itself the top level of a git repository. Before any
git process starts, the repository is checked by reading files: .git must be a real directory, there
must be no commondir redirect, and the repository's config may hold only allowlisted keys. Git then
runs with inherited GIT_* variables removed, an explicit git dir and work tree, the filesystem monitor
off, an empty hooks directory and signing off, so no program the repository names can run.
"""
import json
import os
import shutil
import stat
import subprocess
from dataclasses import dataclass
from typing import Optional

from . import gitconfig, safeio, secrets
from .paths import STATE_FILES
from .render import strip_controls

TIMEOUT = 10  # per git call; a hung git must not stall the end of a turn for long

OPERATIONS = (
    ("rebase-merge", "rebase in progress", "Finish or abort the rebase; scout commits at the next turn."),
    ("rebase-apply", "rebase in progress", "Finish or abort the rebase; scout commits at the next turn."),
    ("MERGE_HEAD", "merge in progress", "Finish or abort the merge; scout commits at the next turn."),
    ("CHERRY_PICK_HEAD", "cherry-pick in progress",
     "Finish or abort the cherry-pick; scout commits at the next turn."),
    ("REVERT_HEAD", "revert in progress", "Finish or abort the revert; scout commits at the next turn."),
)


@dataclass
class Outcome:
    kind: str  # nothing | committed | refused | pending
    reason: str = ""
    action: str = ""
    commit: Optional[str] = None


def _refuse(reason, action):
    return Outcome("refused", reason, action)


def check_repository(state_dir):
    """Read-only checks before any git process. Returns an Outcome or None when the repo looks safe.

    Outcome 'nothing' means there is no repository opened for scout.
    """
    dotgit = os.path.join(state_dir, ".git")
    try:
        info = os.lstat(dotgit)
    except FileNotFoundError:
        return Outcome("nothing")
    shown = "~/.scout/.git" if state_dir.endswith(os.sep + ".scout") else dotgit
    if not stat.S_ISDIR(info.st_mode):
        return _refuse(".git is a file or link, not a directory",
                       f"Scout only commits to a repository whose .git is a real directory; check what {shown} "
                       "points to.")
    if os.path.lexists(os.path.join(dotgit, "commondir")):
        return _refuse("the repository has a commondir redirect",
                       f"Remove {shown}/commondir if you did not create it.")
    text, status = safeio.read_text(os.path.join(dotgit, "config"), max_bytes=256 * 1024)
    if status == safeio.MISSING:
        text = ""
    elif status != safeio.OK:
        return _refuse("the repository config cannot be read", f"Check {shown}/config.")
    bad = gitconfig.disallowed(text)
    if bad:
        return _refuse(f"the repository config holds an unexpected key, {bad}",
                       f"Remove it from {shown}/config if you did not set it "
                       f"(git config --file {shown}/config --unset {bad}).")
    return None


class Git:
    def __init__(self, state_dir, env, hooks_dir):
        self.state_dir = state_dir
        self.exe = shutil.which("git", path=env.get("PATH", os.defpath))
        self.env = {k: v for k, v in env.items() if not k.startswith("GIT_")}
        self.env.update({"GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"})
        self.prefix = [self.exe or "git", f"--git-dir={os.path.join(state_dir, '.git')}",
                       f"--work-tree={state_dir}", "-c", "core.fsmonitor=false",
                       "-c", f"core.hooksPath={hooks_dir}", "-c", "commit.gpgsign=false"]

    def run(self, *args):
        return subprocess.run(self.prefix + list(args), cwd=self.state_dir, env=self.env, capture_output=True,
                              text=True, timeout=TIMEOUT, stdin=subprocess.DEVNULL)


def _changed(git):
    result = git.run("status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *STATE_FILES)
    if result.returncode != 0:
        return None, result.stderr
    names = []
    for entry in result.stdout.split("\0"):
        if len(entry) > 3:
            names.append(entry[3:])
    return sorted({n for n in names if n in STATE_FILES}), ""


def _head_state(git):
    result = git.run("show", "HEAD:state.json")
    if result.returncode != 0:
        return {}
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _message(git, state, changed, today):
    before = _head_state(git)
    runs, runs_before = state.get("run_log") or [], before.get("run_log") or []
    picks, picks_before = state.get("suggestion_log") or [], before.get("suggestion_log") or []
    if isinstance(runs, list) and len(runs) > len(runs_before if isinstance(runs_before, list) else []):
        last = runs[-1] if isinstance(runs[-1], dict) else {}
        kind, line = "refresh", str(last.get("summary", "run recorded"))
    elif isinstance(picks, list) and len(picks) > len(picks_before if isinstance(picks_before, list) else []):
        last = picks[-1] if isinstance(picks[-1], dict) else {}
        kind, line = "suggest", str(last.get("item_id", "suggestion recorded"))
    else:
        kind, line = "update", ", ".join(changed)
    line = strip_controls(line.splitlines()[0] if line.splitlines() else line)
    if len(line) > 100:
        line = line[:99] + "…"
    return f"scout: {kind} {today.isoformat()} — {line}"


def _failure_from_git(stderr):
    text = stderr or ""
    if "index.lock" in text:
        return ("another git process holds the state repository (index.lock)",
                "Close the other git process; scout retries at the next turn.")
    if "Please tell me who you are" in text or "empty ident" in text:
        return ("git user name or email not set",
                "Set them with git config --global user.name and user.email; scout retries at the next turn.")
    first = next((line for line in text.splitlines() if line.strip()), "unknown error")
    return (f"git failed: {strip_controls(first)[:160]}",
            "Run git -C ~/.scout status to see why; scout retries at the next turn.")


def run(state_dir, env, hooks_dir, record, today):
    """Commit changed state files. Mutates record['invalid_pending']. Returns an Outcome."""
    early = check_repository(state_dir)
    if early is not None:
        return early
    git = Git(state_dir, env, hooks_dir)
    if git.exe is None:
        return Outcome("nothing")
    changed, error = _changed(git)
    if changed is None:
        reason, action = _failure_from_git(error)
        return _refuse(reason, action)
    if not changed:
        record.pop("invalid_pending", None)
        _record_ahead(git, record)
        return Outcome("nothing")

    gitdir = os.path.join(state_dir, ".git")
    for marker, reason, action in OPERATIONS:
        if os.path.lexists(os.path.join(gitdir, marker)):
            return _refuse(reason, action)
    head, status = safeio.read_text(os.path.join(gitdir, "HEAD"), max_bytes=4096)
    if status != safeio.OK or not head.startswith("ref: "):
        return _refuse("detached HEAD", "Check out a branch in ~/.scout; scout commits at the next turn.")

    contents = {}
    for name in changed:
        text, status = safeio.read_text(os.path.join(state_dir, name))
        if status == safeio.MISSING:
            continue  # a deletion; committed as such
        if status != safeio.OK:
            return _refuse(f"{name} is not a readable regular file", f"Check ~/.scout/{name}.")
        contents[name] = text
    for name, text in contents.items():
        if name.endswith(".json"):
            try:
                json.loads(text)
            except ValueError:
                if record.get("invalid_pending"):
                    return _refuse(f"{name} does not parse", "Fix or restore it; scout commits once it parses.")
                record["invalid_pending"] = True
                return Outcome("pending")
    record.pop("invalid_pending", None)
    for name, text in contents.items():
        pattern = secrets.find(text)
        if pattern:
            return _refuse(f"possible secret in {name} ({pattern})",
                           f"Remove it from ~/.scout/{name}; scout commits at the next turn.")

    try:
        state = json.loads(contents["state.json"]) if "state.json" in contents else {}
    except ValueError:
        state = {}
    message = _message(git, state if isinstance(state, dict) else {}, changed, today)
    for args in (("add", "--", *changed), ("commit", "-q", "--no-verify", "-m", message, "--", *changed)):
        result = git.run(*args)
        if result.returncode != 0:
            reason, action = _failure_from_git(result.stderr + result.stdout)
            return _refuse(reason, action)
    head = git.run("rev-parse", "--short", "HEAD")
    _record_ahead(git, record)
    return Outcome("committed", commit=head.stdout.strip() or None)


def _record_ahead(git, record):
    """Local count of commits not on the upstream; None without an upstream. Recomputed on every run
    with a repository, so a push made in between is reflected (code review 2026-12-14)."""
    upstream = git.run("rev-list", "--count", "@{u}..HEAD")
    text = upstream.stdout.strip()
    record["ahead"] = int(text) if upstream.returncode == 0 and text.isdigit() else None
