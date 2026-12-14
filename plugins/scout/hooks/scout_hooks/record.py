"""The hook-owned record in the plugin data directory, plus a read-only mirror the model can read.

Only hooks write here. The record holds failure records, which notices were shown on which day, the
days a session started, and similar bookkeeping. No security decision rests on it alone.
"""
import fcntl
import json
import os
import time

from . import safeio

RECORD = "record.json"
LOCK = "record.lock"
VIEW = "record-view.json"


class Record:
    """Context manager: holds an exclusive lock on the record while it is in use.

    If the lock cannot be had within `wait` seconds, the record is loaded read-only and not saved.
    Without a plugin data directory, the record is empty and nothing is saved.
    """

    def __init__(self, paths, wait=2.0):
        self.paths = paths
        self.wait = wait
        self.data = {}
        self.writable = False
        self._lock = None

    def __enter__(self):
        directory = self.paths.data_dir
        if not directory:
            return self
        os.makedirs(directory, mode=0o700, exist_ok=True)
        self._lock = open(os.path.join(directory, LOCK), "a")
        deadline = time.monotonic() + self.wait
        while True:
            try:
                fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.writable = True
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.05)
        data, status = safeio.load_json(os.path.join(directory, RECORD))
        self.data = data if status == safeio.OK and isinstance(data, dict) else {}
        return self

    def save(self):
        if not (self.writable and self.paths.data_dir):
            return
        safeio.atomic_write_json(os.path.join(self.paths.data_dir, RECORD), self.data)
        try:
            safeio.atomic_write_json(os.path.join(self.paths.cache_dir, VIEW), self.data)
        except OSError:
            pass

    def __exit__(self, *exc):
        if self._lock is not None:
            try:
                fcntl.flock(self._lock, fcntl.LOCK_UN)
            finally:
                self._lock.close()
        return False
