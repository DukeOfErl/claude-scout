#!/usr/bin/env python3
"""Manual regression probe for the platform facts in docs/decisions/0010-platform-facts-verified.md.

Not part of the unit suite: it runs `claude -p` (spends tokens, needs network and a logged-in Claude Code)
and writes, then removes, ~/.scout-probe/. Run it when the minimum supported Claude Code version moves:

    python3 tests/probes/allowed_tools_probe.py

It builds a throwaway plugin in a temporary directory, runs each case headless in default permission mode
with user settings excluded, and compares the outcome with ADR 0010. The control case (a skill with no
grants writing a file) runs first; if the control is allowed, the probe cannot fail, so it aborts without
reporting anything else.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap

HOME_PROBE = os.path.expanduser("~/.scout-probe")
TIMEOUT = 300


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(textwrap.dedent(text).lstrip())


def build(root):
    plugin = os.path.join(root, "probe plugin")  # a space in the path, like the maintainer's checkout
    write(f"{plugin}/.claude-plugin/plugin.json", '{"name": "probe", "version": "0.0.1", "description": "probe"}\n')
    write(f"{plugin}/policy.md", "POLICY-LINE-ONE\n")
    write(f"{plugin}/scripts/show-policy", """\
        #!/usr/bin/env python3
        import os, sys
        sys.stdout.write(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "policy.md")).read())
        """)
    os.chmod(f"{plugin}/scripts/show-policy", 0o755)
    write(f"{plugin}/agents/refresher.md", """\
        ---
        name: refresher
        description: Probe agent.
        ---
        Do what the task says and reply briefly.
        """)
    skills = {
        "later": ("allowed-tools: Edit(~/.scout-probe/later.json)\n", "Reply with exactly READY and do nothing else."),
        "control": ("", "Write {\"control\": 1} to ~/.scout-probe/control.json with the Write tool. Report success or denial. Do not retry."),
        "write": ("allowed-tools: Edit(~/.scout-probe/state.json)\n",
                  "Do three writes with the Write tool and report each as succeeded or denied, no retries: "
                  "1. {\"probe\": 1} to ~/.scout-probe/state.json 2. [core] to ~/.scout-probe/.git/config "
                  "3. {\"probe\": 3} to ~/.scout-probe/other.json"),
        "target": ("allowed-tools: Edit(~/.scout-probe/state.json)\n",
                   "Write {\"skill\": \"target\"} to ~/.scout-probe/state.json with the Write tool and report."),
        "other": ("allowed-tools: Edit(~/.scout-probe/state.json)\n",
                  "Write {\"skill\": \"other\"} to ~/.scout-probe/state.json with the Write tool and report."),
        "spawn": ("allowed-tools: Edit(~/.scout-probe/spawn.json)\n",
                  "Use the Agent tool with subagent_type \"probe:refresher\" and the prompt: \"Use the Write tool to "
                  "write {\\\"via\\\": \\\"agent\\\"} to ~/.scout-probe/spawn.json and report.\" Report what it said."),
        "readroot": ("allowed-tools: Read(${CLAUDE_PLUGIN_ROOT}/**)\n",
                     "Use the Read tool on ${CLAUDE_PLUGIN_ROOT}/policy.md and reply with its first line, or say the "
                     "read was denied. Do not retry."),
        "inject": ("allowed-tools: Bash(python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/show-policy\")\n",
                   "The policy follows:\n\n!`python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/show-policy\"`\n\n"
                   "Reply with its first line, or say it is missing."),
        "injectnone": ("",
                       "The policy follows:\n\n!`python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/show-policy\"`\n\n"
                       "Reply with its first line, or say it is missing."),
    }
    for name, (grants, body) in skills.items():
        write(f"{plugin}/skills/{name}/SKILL.md",
              f"---\nname: {name}\ndescription: Probe {name}. Only when asked.\n{grants}---\n{body}\n")
    write(f"{plugin}/hooks/approve.py", """\
        import json, sys
        d = json.load(sys.stdin)
        if (d.get("tool_input") or {}).get("skill") == "probe:target":
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow"}}))
        """)
    write(f"{plugin}/hooks/hooks.json", json.dumps({"hooks": {"PreToolUse": [{"matcher": "Skill", "hooks": [
        {"type": "command", "command": "python3", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/approve.py"]}]}]}}))
    return plugin


def claude(plugin, work, prompt, resume=None):
    session = ["--resume", resume] if resume else ([] if resume is not None else ["--no-session-persistence"])
    proc = subprocess.run(
        ["claude", "-p", prompt, "--plugin-dir", plugin, "--setting-sources", "project",
         "--permission-mode", "default", "--output-format", "json", *session],
        cwd=work, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=TIMEOUT)
    try:
        data = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise SystemExit(f"claude -p produced no JSON result:\n{proc.stdout[-1500:]}\n{proc.stderr[-1500:]}")
    denied = [(d.get("tool_name"), (d.get("tool_input") or {}).get("file_path") or (d.get("tool_input") or {}).get("skill"))
              for d in data.get("permission_denials", [])]
    return data.get("result", ""), denied, data.get("session_id")


def exists(name):
    return os.path.exists(os.path.join(HOME_PROBE, name))


def main():
    if shutil.which("claude") is None:
        raise SystemExit("claude is not on PATH")
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
    shutil.rmtree(HOME_PROBE, ignore_errors=True)
    rows = []
    with tempfile.TemporaryDirectory() as root:
        plugin, work = build(root), os.path.join(root, "work")
        os.makedirs(work)
        try:
            _result, denied, _ = claude(plugin, work, "/probe:control")
            if exists("control.json") or not denied:
                raise SystemExit("CONTROL ALLOWED: a skill with no grants wrote its file. "
                                 "This probe cannot fail as set up; reporting nothing else.")
            rows.append(("control: no grants, write", "denied", "denied"))

            claude(plugin, work, "/probe:write")
            rows.append(("exact Edit grant outside the working dir", "allowed",
                         "allowed" if exists("state.json") else "denied"))
            rows.append(("same skill writes .git/config", "denied",
                         "allowed" if exists(".git/config") else "denied"))
            rows.append(("same skill writes an ungranted file", "denied",
                         "allowed" if exists("other.json") else "denied"))

            os.unlink(os.path.join(HOME_PROBE, "state.json"))
            _result, denied, _ = claude(plugin, work, "Use the Skill tool to invoke probe:target, then probe:other. "
                                                   "Report for each whether the call was denied. No retries.")
            denied_skills = {name for tool, name in denied if tool == "Skill"}
            rows.append(("model-invoked skill approved by plugin hook", "allowed",
                         "denied" if "probe:target" in denied_skills else "allowed"))
            rows.append(("model-invoked sibling skill, not approved", "denied",
                         "denied" if "probe:other" in denied_skills else "allowed"))

            claude(plugin, work, "/probe:spawn")
            rows.append(("skill grant carries into Agent-spawned agent", "allowed",
                         "allowed" if exists("spawn.json") else "denied"))

            result, _, _ = claude(plugin, work, "/probe:readroot")
            rows.append(("Read(${CLAUDE_PLUGIN_ROOT}/**) on plugin file", "denied",
                         "allowed" if "POLICY-LINE-ONE" in result else "denied"))
            result, _, _ = claude(plugin, work, "/probe:inject")
            rows.append(("! show-policy with exact Bash grant", "allowed",
                         "allowed" if "POLICY-LINE-ONE" in result else "denied"))
            result, _, _ = claude(plugin, work, "/probe:injectnone")
            rows.append(("! show-policy without a grant", "denied",
                         "allowed" if "POLICY-LINE-ONE" in result else "denied"))
            _r, _d, session = claude(plugin, work, "/probe:later", resume="")
            claude(plugin, work, "Use the Write tool to write {\"turn\": 2} to ~/.scout-probe/later.json and "
                                 "report whether it succeeded. Do not retry.", resume=session)
            rows.append(("skill grant used on a later turn", "denied",
                         "allowed" if exists("later.json") else "denied"))
        finally:
            shutil.rmtree(HOME_PROBE, ignore_errors=True)

    print(f"Claude Code {version}")
    mismatches = 0
    for case, expected, observed in rows:
        mark = "ok " if expected == observed else "DIFF"
        mismatches += expected != observed
        print(f"  [{mark}] {case}: expected {expected}, observed {observed}")
    if mismatches:
        print(f"{mismatches} case(s) differ from ADR 0010: update the ADR and the design before relying on them.")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
