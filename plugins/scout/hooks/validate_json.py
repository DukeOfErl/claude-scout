"""PostToolUse hook: validate scout's JSON state files when Claude writes them (state-validation spec).

On a parse error, exit 2 with "<file>:<line>:<col>: <message>" on stderr. For PostToolUse that text
goes back to Claude, which repairs the file in the same turn. Everything else exits 0 silently.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from scout_hooks import safeio
    from scout_hooks.paths import paths as resolve_paths
    UNAVAILABLE = None
except ImportError as exc:  # stay quiet on a platform scout does not support
    UNAVAILABLE = exc


def check(payload, env):
    """Return (exit code, stderr text)."""
    tool_input = payload.get("tool_input") if isinstance(payload, dict) else None
    file_path = (tool_input or {}).get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(file_path, str) or not file_path:
        return 0, ""
    p = resolve_paths(env)
    cwd = payload.get("cwd") or os.getcwd()
    target = os.path.realpath(os.path.join(cwd, os.path.expanduser(file_path)))
    state_dir = os.path.realpath(p.state_dir)
    if not target.startswith(state_dir + os.sep) or not target.endswith(".json"):
        return 0, ""
    text, status = safeio.read_text(target)
    if status != safeio.OK:
        return 0, ""
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        return 2, (f"{p.display(target)}:{exc.lineno}:{exc.colno}: {exc.msg}. "
                   "This scout state file is not valid JSON; repair it now.")
    return 0, ""


def main():
    if UNAVAILABLE is not None:
        return 0
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0
    try:
        code, message = check(payload, os.environ)
    except Exception as exc:  # never fail a tool call because of this hook
        print(f"scout validate_json: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 0
    if message:
        print(message, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
