"""PreToolUse hook on Skill: approve exactly scout's two model-invoked commands (design D9).

A model-invoked skill that carries allowed-tools needs approval each time (ADR 0010). Scout's refresh
and suggest are started by Claude when they are due, so the plugin approves those two by exact name.
Every other call gets no decision at all, so the normal permission flow applies. It never denies.
"""
import json
import sys

ALLOWED = frozenset({"scout:refresh", "scout:suggest"})


def decide(payload):
    if not isinstance(payload, dict) or payload.get("tool_name") != "Skill":
        return {}
    tool_input = payload.get("tool_input")
    skill = tool_input.get("skill") if isinstance(tool_input, dict) else None
    if not isinstance(skill, str) or skill not in ALLOWED:
        return {}
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "allow",
        "permissionDecisionReason": f"scout approves its own {skill} command",
    }}


def main():
    try:
        output = decide(json.loads(sys.stdin.read() or "{}"))
    except Exception:
        return 0
    if output:
        print(json.dumps(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
