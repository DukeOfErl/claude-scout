"""Resolve a working directory to its project by reading .git files, never by running git.

Running git in an untrusted working directory would execute whatever its config names (for example
core.fsmonitor). Reading the files gives the same answer for the cases scout needs: a normal
checkout, and a linked worktree, which belongs to its main checkout's project.
"""
import hashlib
import os

from . import safeio

SUMMARY_SOURCES = ("CLAUDE.md", "README.md")


def _gitdir_of(dotgit):
    """For a .git file ('gitdir: X'), return X resolved; for a .git directory, return it."""
    if os.path.isdir(dotgit) and not os.path.islink(dotgit):
        return dotgit
    text, status = safeio.read_text(dotgit, max_bytes=4096)
    if status != safeio.OK or not text.startswith("gitdir:"):
        return None
    target = text[len("gitdir:"):].strip()
    return os.path.normpath(os.path.join(os.path.dirname(dotgit), target))


def resolve_project(cwd, max_depth=64):
    """Return the project path for cwd, or None when cwd is not inside a git checkout."""
    current = os.path.abspath(cwd)
    for _ in range(max_depth):
        dotgit = os.path.join(current, ".git")
        if os.path.lexists(dotgit):
            gitdir = _gitdir_of(dotgit)
            if gitdir is None:
                return current
            common_text, status = safeio.read_text(os.path.join(gitdir, "commondir"), max_bytes=4096)
            if status == safeio.OK and common_text.strip():
                common = os.path.normpath(os.path.join(gitdir, common_text.strip()))
                if os.path.basename(common) == ".git":
                    return os.path.dirname(common)
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return None
        current = parent
    return None


def summary_hash(project):
    """Return (source file name, 16-hex sha256) for the project's summary source, or (None, None)."""
    for name in SUMMARY_SOURCES:
        text, status = safeio.read_text(os.path.join(project, name), max_bytes=2 * 1024 * 1024, follow=True)
        if status == safeio.OK:
            return name, hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    return None, None
