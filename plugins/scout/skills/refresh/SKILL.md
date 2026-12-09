---
name: refresh
description: Refresh scout's GenAI digest from its sources. It records sightings, applies the traction gate, reviews and scores promotions, and rewrites the digest. Runs in the background. Use when the session context says the daily scout refresh is due, at the first natural pause, or when the user asks to refresh scout.
context: fork
agent: scout:refresher
background: true
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/bin/show-policy")
  - Read(~/.scout/**)
  - Read(~/.cache/scout/**)
  - Edit(~/.scout/state.json)
  - Edit(~/.scout/digest.md)
  - Edit(~/.scout/profile.json)
  - WebFetch(domain:genaipm.com)
  - WebFetch(domain:latent.space)
  - WebFetch(domain:tldr.tech)
  - WebFetch(domain:huggingface.co)
  - WebSearch
---

!`python3 "${CLAUDE_PLUGIN_ROOT}/bin/show-policy"`

---

You are running `/scout:refresh` under the policy above. Follow its `/scout:refresh` section from step 1
to step 7, including its first check (no profile, then stop) and its rule never to refresh while
`state.json` does not parse. Profile maintenance applies in passing. Your final message is the run
report the user sees: keep it to a few lines.
