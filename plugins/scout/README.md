# scout

Tracks curated GenAI sources, keeps a traction-gated, reviewed and scored digest of tools and concepts,
and suggests one high-value item at the right moment, matched to your projects and learning goals.

Install, inside a Claude Code session:

```
/plugin marketplace add DukeOfErl/claude-scout
/plugin install scout@claude-scout
```

- `/scout:suggest`: one suggestion now, or an honest "nothing clears the bar". The first run sets scout up.
- `/scout:refresh`: refresh the digest (normally started for you once a day, in the background).
- `/scout:status`: digest, statuses, and whether a suggestion is due.

Requires Claude Code 2.1.340 or later and `python3` on `PATH`. Supported on Linux, macOS and WSL. On macOS,
`python3` must be a real interpreter, not the system stub. State lives in `~/.scout/`.

Its small Python hooks run with your user permissions, outside Claude Code's sandbox. They:
- tell Claude when a refresh or suggestion is due;
- check scout's state files when they are written;
- approve scout's own three commands;
- commit the state to `~/.scout` if that folder is a git repository of its own.

They never run anything in your projects.

Full documentation: https://github.com/DukeOfErl/claude-scout
