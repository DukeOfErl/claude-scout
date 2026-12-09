---
name: status
description: Report scout's state. Shows the digest, item statuses, recent suggestions, whether a suggestion is due, persistence problems and unpushed commits. Use when the user asks for scout's status or a scout warning tells them to run it.
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/bin/show-policy")
  - Read(~/.scout/**)
  - Read(~/.cache/scout/**)
---

!`python3 "${CLAUDE_PLUGIN_ROOT}/bin/show-policy"`

---

You are running `/scout:status` under the policy above.

1. If `~/.scout/profile.json` does not exist, answer
   `Scout: not set up yet. Run /scout:suggest to set up.` and stop.
2. Use the Agent tool with `subagent_type: "scout:reader"` and pass it the policy's `/scout:status`
   section. Ask it to read `~/.scout/state.json`, `~/.scout/digest.md`, `~/.scout/profile.json` and
   `~/.cache/scout/record-view.json`, and to return the report that section describes. It must change
   nothing.
3. Show the report. If it lists unpushed commits, you may ask the push question once (policy:
   Persistence).
