# scout

Tracks curated GenAI sources, keeps a traction-gated, reviewed and scored digest of tools and concepts,
and suggests one high-value item at the right moment, matched to your projects and learning goals.

Install, inside a Claude Code session:

```
/plugin marketplace add DukeOfErl/claude-scout
/plugin install scout@claude-scout
```

- `/scout:suggest`: one suggestion now, or an honest "nothing clears the bar". The first run sets scout up.
- `/scout:refresh`: refresh the digest (normally started for you once a day).
- `/scout:status`: digest, statuses, and whether a suggestion is due.

Requires `python3` on `PATH`. Supported on Linux, macOS and WSL. State lives in `~/.scout/`.
Hooks run with your user permissions, outside Claude Code's sandbox.

Full documentation: https://github.com/DukeOfErl/claude-scout
