# Scout — turn GenAI overwhelm into just-in-time project-targeted suggestions

A [Claude Code](https://claude.com/claude-code) plugin that scouts the latest GenAI developments and turns them into project-targeted suggestions — traction-gated, reviewed, and scored, surfacing **exactly one** at a time.

## The problems

Keeping up with GenAI feels like this:

- **Too much, too fast.** Fifty launches a week, five newsletters a day. Reading it all is a part-time job; skipping it all feels like falling behind.
- **Hype is indistinguishable from traction.** Everything trends on launch day. By the time you try the viral thing, it's abandoned — or nobody beyond its own developers ever actually used it.
- **You only hear the pitch.** Announcements don't mention the 51% hallucination rate, the pricing cliff, or the better-established alternative.
- **None of it knows what you're building.** Generic roundups can't say whether a tool fits your stack, your project stage, or your learning goals.
- **It arrives at the wrong moment.** The interesting link lands while you're heads-down, and dies in a tab.

## The solution

Five mechanisms, each aimed at a pain point:

| Mechanism | Addresses |
|---|---|
| **Traction gate** — emerging items need sightings in ≥2 independent sources ≥14 days apart, plus third-party usage evidence | Launch hype, single-dev demos |
| **Promotion review** — critical-reviews search + comparables check before anything becomes suggestible; a clearly better alternative *replaces* the item | One-sided pitches, missed alternatives |
| **Scored cards** — standard / emerging / friction / value, 1–5 | Judgment at a glance instead of vibes |
| **Living project profile** — auto-built from your repos, refreshed as they change, dormant when you stop touching them | Generic, stack-blind recommendations |
| **Cap + timing** — default at least 7 days between suggestions, offered only at a stage match or a lull | Overwhelm, badly timed interruptions |

A suggestion looks like this:

```
╭──────────────────────────────────────────────────╮
  LANGFUSE  ·  tool  ·  standard

  Standard  ★★★★☆     Emerging  ★★★☆☆
  Friction  ★★☆☆☆     Value     ★★★★☆
  ───────────────────────────────────────────────
  Open-source LLM tracing/observability + evals;
  drop-in LangChain callback.

  Caveats:       self-host stack is heavy — use cloud tier
  Alternatives:  Arize Phoenix — best no-SaaS fallback
  Sources:  langfuse.com · via LangSmith comparables review
╰──────────────────────────────────────────────────╯
```

## How it works

Once a day, at the first natural pause in a session, scout refreshes in the background. It fetches the curated channels, records dated sightings per item, applies the traction gate and the promotion review, and rewrites your personal digest: a scored shortlist, plus a watching list with promote-conditions.

The default channels are [GenAI PM wiki](https://genaipm.com/wiki/tools?sort=recent), [AINews](https://latent.space/feed) and [TLDR AI](https://tldr.tech/api/rss/ai); you can swap them at onboarding.

Suggestions come only from the reviewed shortlist, and always carry the card, the caveats, and a dual citation: the aggregator *and* the original source. Scout asks once per project whether to track it, and keeps descriptions fresh from your CLAUDE.md or README.

## Install

Requires Claude Code 2.1.340 or later (the version tested), and `python3` on `PATH`. Supported on Linux, macOS and WSL; native Windows is not supported.

Inside a Claude Code session:

```
/plugin marketplace add DukeOfErl/claude-scout
/plugin install scout@claude-scout
```

From a shell, `claude plugin install scout --marketplace DukeOfErl/claude-scout` does both in one step. Installing inside a session shows the settings dialog. Your settings file needs no edits.

On macOS, `python3` must be a real interpreter (from the Command Line Tools, Homebrew or python.org). Without one, the system's `python3` stub opens an install dialog whenever a hook runs.

**Then run `/scout:suggest`.** The first run asks two questions: your learning goals, and whether to keep the default sources. It then starts the first refresh. Standard tools can be suggested after that first refresh; emerging ones need sightings at least 14 days apart.

### Settings

Each setting is a row in `/config` (Claude Code 2.1.269 or later), or run `/plugin configure scout@claude-scout`.

- **Days between suggestions**: at least this many days between unprompted suggestions. Empty means 7.

### Updates

Third-party marketplaces do not update automatically. To update, run `/plugin marketplace update claude-scout` and restart. Read the CHANGELOG first: scout's hooks run code on your machine (see below).

## Usage

- `/scout:suggest`: suggest one worthwhile item now, or hear honestly that nothing clears the bar. The first run sets scout up.
- `/scout:refresh`: refresh the digest now. Normally Claude starts it for you once a day, saying why in one sentence.
- `/scout:status`: the digest, statuses, recent suggestions, and any problem scout has noticed.

## What runs on your machine

Scout's hooks are small Python scripts that run **with your user permissions, outside Claude Code's sandbox**:

- **At session start**, a hook tells Claude whether a refresh or a suggestion is due, and which project you're in. It finds the project by reading `.git` files; it never runs git there. It shows you at most three lines, and only when something needs your attention.
- **When Claude writes a scout state file**, a hook checks that the JSON parses. If it doesn't, Claude repairs it straight away.
- **When Claude starts `/scout:refresh`, `/scout:suggest` or `/scout:status` itself**, a hook approves exactly those three commands, so a due refresh, or a status you asked for in words, doesn't stop to ask. Every other command goes through your normal permissions.
- **At the end of each turn**, a hook commits changed state files, but only if `~/.scout/` is itself a git repository.
  - Before running git, it checks that repository's `.git`, and refuses anything unusual in its config.
  - It runs git with your repository hooks and the filesystem monitor turned off.
  - It refuses to commit anything that looks like a key or token.

  Scout never pushes on its own. It may ask once in a session, showing you exactly what would go.

**Don't add allow rules for `~/.scout`** to your settings. The plugin's own grants already cover the three state files, and a settings rule would also widen what sandboxed shell commands may write.

The marketplace clone in `~/.claude/plugins/marketplaces/` holds this whole repository, including the developer docs. Only `plugins/scout/` is loaded.

## Your state

`~/.scout/` holds `state.json`, `digest.md` and `profile.json`. They are **personal**: two people with identical rules get different digests, by design. Never commit them to this repository.

To keep a history, make `~/.scout/` a git repository of its own, for example:

```
git init ~/.scout
printf '*\n!.gitignore\n!state.json\n!digest.md\n!profile.json\n' > ~/.scout/.gitignore
```

Scout then commits after every turn that changes state. A future release offers to create a private backup repository during onboarding. Scout never commits into a repository that merely contains `~/.scout`, such as a dotfiles repository in your home directory.

## Upgrading from 0.1.0

0.1.0 was a skill you cloned and wired up by hand. Remove those pieces first, then install the plugin:

1. In `~/.claude/settings.json`, remove two things:
   - the SessionStart hook that runs `scout/check-due.sh`;
   - the scout allow rules: `Read(~/.claude/scout/**)`, `Edit(~/.claude/scout/**)`, `Write(~/.claude/scout/**)`, `Bash(bash ~/.claude/scout/validate.sh:*)`.

   Keep the `WebFetch`/`WebSearch` rules only if something else uses them. If you added a sandbox `allowWrite` for the repository that held your state, remove it too.
2. Remove the cloned skill: `~/.claude/skills/scout`.
3. If your own `CLAUDE.md` mentions `/scout` or `~/.claude/skills/scout/SKILL.md`, update it to `/scout:suggest` and `~/.scout/`.
4. Move your state: copy `state.json`, `digest.md` and `profile.json` from `~/.claude/scout/` to `~/.scout/`.
5. Install the plugin as above, and set "Days between suggestions" to your old value. Until you do, scout reads the value left in `profile.json` and reminds you.

If any 0.1.0 piece is still active, scout's session-start warning names it.

| 0.1.0 | 0.2.0 |
|---|---|
| `/scout` | `/scout:suggest` |
| `/scout scout` | `/scout:refresh` |
| `/scout status` | `/scout:status` |

## Contributing

- Branch per change, PR to `main`, keep `CHANGELOG.md` current. Developer notes are in `CLAUDE.md`; decisions are in `docs/decisions/`.
- Run the tests (`python3 -m unittest discover -s tests -t .`) and `claude plugin validate --strict .`.
- **Proposing a new source**: state its role and why it won't smuggle launch hype into the discovery role. The roles are:
  - *discovery*: broad, aggregated, recurring;
  - *corroboration*: independent hands-on voices;
  - *calibration*: periodic adoption-staged reports.

  Single-voice diaries don't qualify for discovery.
- **Gate and scoring changes are policy debates**: the PR diff of `plugins/scout/policy.md` *is* the proposal; argue it in the PR.
- Share conclusions ("X beat Y for solo devs") in discussions or notes, never your state files.

## License

MIT
