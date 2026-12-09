---
name: suggest
description: Suggest one traction-gated, reviewed GenAI tool or concept that fits the current project and the user's learning goals, or say honestly that nothing clears the bar. The first run sets scout up. Use when the user asks for a scout suggestion, or when the session context says a scout suggestion is due and the moment is a stage match or a lull.
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/bin/show-policy")
  - Read(~/.scout/**)
  - Read(~/.cache/scout/**)
  - Edit(~/.scout/state.json)
  - Edit(~/.scout/profile.json)
---

!`python3 "${CLAUDE_PLUGIN_ROOT}/bin/show-policy"`

---

You are running `/scout:suggest` under the policy above. The "Days between suggestions" setting is
`${user_config.min_days_between_suggestions}`; an empty value, or this placeholder left unreplaced,
means unset.

1. **Not set up yet.** If `~/.scout/profile.json` does not exist, run onboarding here (policy: First
   run). It ends by starting `/scout:refresh`. Then stop: there is nothing to suggest yet.
2. **Choose in a fork.** Otherwise, use the Agent tool with `subagent_type: "scout:reader"`. Give it,
   in its prompt:
   - the policy's sections on eligibility, cap, selection, the card template and Recording;
   - the effective minimum days (policy: Settings);
   - whether this run is prompted (the user typed the command or asked) or unprompted;
   - the project line from the session context.

   Ask it to read `~/.scout/state.json`, `~/.scout/digest.md`, `~/.scout/profile.json` and
   `~/.cache/scout/record-view.json`, choose at most one item, record the suggestion in `state.json`,
   and return only one of two things:
   - the item id, the finished card, the considerations and the traction evidence;
   - when nothing qualifies, the closest candidates and what would promote each.

   Do not read `state.json` or `digest.md` yourself.
3. **Present** the result in the policy's mandatory format. When the user reacts, use `scout:reader`
   again to record the reaction, and fix the profile if the reaction says the project description is
   wrong.
4. **Profile maintenance** (policy) applies in passing. If the record view shows unpushed commits, you
   may ask the push question once (policy: Persistence).
