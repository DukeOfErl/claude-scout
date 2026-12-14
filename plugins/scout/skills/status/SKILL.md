---
name: status
description: Report scout's state. Shows the digest, item statuses, recent suggestions, whether a suggestion is due, persistence problems and unpushed commits. Use when the user asks for scout's status, or when a scout warning tells them to run it.
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/show-policy" status)
  - Read(~/.scout/**)
  - Read(~/.cache/scout/**)
---

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/show-policy" status`

---

You are running `/scout:status` under the policy above. The "Days between suggestions" setting is
`${user_config.min_days_between_suggestions}`. An empty value, or this placeholder left unreplaced,
means unset.

1. If `~/.scout/profile.json` does not exist, reply with exactly this line, word for word and nothing
   else, then stop: `Scout: not set up yet. Run /scout:suggest to set up.`
2. Use the Agent tool with `subagent_type: "scout:reader"`. Copy into its prompt, verbatim and not
   summarised:
   - the policy's Settings section and its `/scout:status` section;
   - the setting's value as given above.

   Ask it to read `~/.scout/state.json`, `~/.scout/digest.md`, `~/.scout/profile.json` and
   `~/.cache/scout/record-view.json`, and to return the report that section describes. It must change
   nothing.
3. Show the report. If it lists unpushed commits, you may ask the push question once (policy:
   Persistence). Change nothing else: status is read-only.
