"""File access for hooks, which run with the user's full permissions outside the sandbox.

Reads refuse symlinks in the last path component and anything that is not a regular file (a FIFO
planted in place of a state file must not hang a hook). Writes go through a private temporary file
and an atomic rename, so a planted symlink at a predictable name is never written through.
"""
import errno
import json
import os
import stat
import tempfile

MAX_BYTES = 8 * 1024 * 1024

OK, MISSING, UNREADABLE, INVALID = "ok", "missing", "unreadable", "invalid"


def read_text(path, max_bytes=MAX_BYTES, follow=False):
    """Return (text, status). status is ok, missing or unreadable.

    follow=True follows a symlink in the last component; use it only for files a hook merely reads
    and hashes (a project's CLAUDE.md is often a link to AGENTS.md). The target must still be a
    regular file within the size cap.
    """
    nofollow = 0 if follow else getattr(os, "O_NOFOLLOW", 0)
    flags = os.O_RDONLY | os.O_NONBLOCK | nofollow | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return None, MISSING
    except OSError as exc:
        if exc.errno == errno.ENOTDIR:
            return None, MISSING
        return None, UNREADABLE
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None, UNREADABLE
        chunks, size = [], 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                return None, UNREADABLE
            chunks.append(chunk)
        return b"".join(chunks).decode("utf-8", errors="replace"), OK
    except OSError:
        return None, UNREADABLE
    finally:
        os.close(fd)


def load_json(path, max_bytes=MAX_BYTES):
    """Return (data, status). status is ok, missing, unreadable or invalid."""
    text, status = read_text(path, max_bytes)
    if status != OK:
        return None, status
    try:
        return json.loads(text), OK
    except ValueError:
        return None, INVALID


def atomic_write_json(path, data):
    directory = os.path.dirname(path)
    os.makedirs(directory, mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=1, sort_keys=True)
            handle.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
