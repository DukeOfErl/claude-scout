"""Stop / SubagentStop hook for scout: the one sequential end-of-turn entry point (design D4).

Hooks on one event run in parallel, so everything that must happen in order at the end of a turn runs
here, under the record lock. In this package that is the state commit. It never exits non-zero and
never returns `decision` or `additionalContext`, either of which would make Claude keep going.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from scout_hooks import commit, safeio
    from scout_hooks.paths import paths as resolve_paths
    from scout_hooks.record import Record
    from scout_hooks.render import YELLOW, RESET, strip_controls
    UNAVAILABLE = None
except ImportError as exc:  # e.g. no fcntl on native Windows: stay quiet rather than fail every turn
    UNAVAILABLE = exc

LOCK_WAIT = 15


def _clear_stale_failure(p):
    """No repository any more: a recorded failure no longer has a cause (code review 2026-12-14)."""
    data, status = safeio.load_json(os.path.join(p.data_dir, "record.json"))
    if status != safeio.OK or not isinstance(data, dict) or "persist_failure" not in data:
        return  # the common case stays a single read, with no lock and no write
    with Record(p, wait=LOCK_WAIT) as rec:
        if rec.writable and (rec.data.pop("persist_failure", None) is not None
                             or rec.data.pop("persist_told", None) is not None):
            rec.save()


def handle(payload, env, today):
    p = resolve_paths(env)
    if not p.data_dir:
        return {}
    if not os.path.lexists(os.path.join(p.state_dir, ".git")):
        _clear_stale_failure(p)
        return {}  # the common case: no repository opened for scout
    hooks_dir = os.path.join(p.data_dir, "empty-hooks")
    os.makedirs(hooks_dir, mode=0o700, exist_ok=True)
    with Record(p, wait=LOCK_WAIT) as rec:
        if not rec.writable:
            return {}
        record = rec.data
        outcome = commit.run(p.state_dir, env, hooks_dir, record, today)
        message = None
        if outcome.kind in ("committed", "nothing"):
            record.pop("persist_failure", None)
            record.pop("persist_told", None)
            if outcome.commit:
                record["last_commit"] = outcome.commit
        elif outcome.kind == "refused":
            previous = record.get("persist_failure") or {}
            since = previous.get("since") or today.isoformat()
            record["persist_failure"] = {"since": since, "reason": outcome.reason, "action": outcome.action}
            if record.get("persist_told") != outcome.reason:
                message = (f"{YELLOW}" + strip_controls(f"Scout warning: state not committed since {since} "
                                                        f"({outcome.reason}). {outcome.action}") + f"{RESET}")
                # A SubagentStop message may not reach the user, so only a main-thread Stop counts as told.
                if payload.get("hook_event_name") == "Stop":
                    record["persist_told"] = outcome.reason
        rec.save()
    return {"systemMessage": message} if message else {}


def main():
    if UNAVAILABLE is not None:
        return 0
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        output = handle(payload if isinstance(payload, dict) else {}, os.environ, datetime.date.today())
        if output:
            print(json.dumps(output))
    except Exception as exc:  # never block or fail the end of a turn
        print(f"scout on_stop: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
