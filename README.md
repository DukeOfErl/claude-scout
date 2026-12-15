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

Once a day, at the first natural pause in a session, scout refreshes in the background. It reads the curated sources and notes which tools and concepts each one mentions, and when. It then checks which items have passed the traction gate and the promotion review, and rewrites your personal digest: a short, scored shortlist, plus a watching list that says what each item still needs.

The default sources are [GenAI PM wiki](https://genaipm.com/wiki/tools?sort=recent), [AINews](https://latent.space/feed) and [TLDR AI](https://tldr.tech/api/rss/ai), and you can change them at onboarding. Scout reads the default sources' sites without asking. A source on another site needs one allow rule in your Claude Code settings, for example `WebFetch(domain:example.org)`. Without that rule, the background refresh skips the source and notes it in its report.

Each refresh is a background Claude run: it uses your plan's usage, fetches the sources, and runs a few web searches about the tools it is reviewing. It sends none of your project code anywhere.

Suggestions come only from the reviewed shortlist. Each one carries the card, the caveats, and two citations: the aggregator where scout saw the item *and* the original source.

**Projects.** The first time you work in a new project, scout asks whether to use it to match suggestions. You can say yes, no, or ask again later. On yes, it stores a short summary taken from the project's CLAUDE.md or README, plus its stack, and keeps that summary current when the file changes. A project you haven't opened for about three weeks counts as dormant: it attracts no suggestions until you return to it.

**You can also just say:**

- *"Add the tool X to scout"*, ideally with where you saw it. Scout records this as one sighting from you, and that counts as one independent source. X still has to pass the traction gate and the promotion review before it can be suggested.
- *Paste a newsletter* and ask scout to use it. Scout reads it as a corroborating source for the items it already tracks.
- *Reply to a suggestion* with "adopt it", "park it until <date>" or "not interested", and scout records your answer. "Not interested" keeps the item away for at least 30 days. "That's not what my project does" corrects scout's description of the project.

## Install

Requires Claude Code 2.1.340 or later (the version tested), and `python3` on `PATH`. Supported on Linux, macOS and WSL; native Windows is not supported.

Inside a Claude Code session:

```
/plugin marketplace add DukeOfErl/claude-scout
/plugin install scout@claude-scout
```

From a shell, `claude plugin install scout --marketplace DukeOfErl/claude-scout` does both in one step. Installing inside a session opens scout's settings dialog, which has one setting (below). Nothing else needs configuring, unless you add a source on another site (see How it works).

On macOS, `python3` must be a real interpreter (from the Command Line Tools, Homebrew or python.org). Without one, the system's `python3` stub opens an install dialog whenever a hook runs.

**Then run `/scout:suggest`.** The first run asks two questions: your learning goals, and whether to keep the default sources. It then starts the first refresh, which runs in the background while you keep working.

- **Established tools** can be suggested once that refresh finishes.
- **New, rising tools** wait until at least two independent sources have mentioned them 14 or more days apart.

So early answers are often "nothing yet", which is scout working as intended.

### Settings

The setting is a row in `/config`, or run `/plugin configure scout@claude-scout`.

- **Days between suggestions**: at least this many days between suggestions scout makes on its own. Empty means 7.

### Updates

Third-party marketplaces do not update automatically. To update, run `/plugin marketplace update claude-scout`, then restart Claude Code. Check the [CHANGELOG](CHANGELOG.md) first: scout's hooks run code on your machine (see below).

## Usage

- `/scout:suggest`: suggest one worthwhile item now, or hear honestly that nothing clears the bar. The first run sets scout up.
- `/scout:refresh`: refresh the digest now. Normally Claude starts it for you once a day, saying why in one sentence.
- `/scout:status`: the digest, statuses, recent suggestions, and any problem scout has noticed.

## What runs on your machine

Scout's hooks are small Python scripts that run **with your user permissions, outside Claude Code's sandbox**:

- **At session start**, a hook tells Claude whether a refresh or a suggestion is due, and which project you're in. It works out the project, and whether its CLAUDE.md or README changed, by reading files only; it runs nothing in your project. It shows you at most three lines, and only when something needs your attention.
- **When Claude writes a scout state file**, a hook checks that the JSON parses. If it doesn't, Claude repairs it straight away.
- **When Claude starts `/scout:refresh`, `/scout:suggest` or `/scout:status` itself**, a hook approves exactly those three commands. So a due refresh, or a status you asked for in words, doesn't stop to ask. Every other command goes through your normal permissions.
- **At the end of each turn**, if `~/.scout/` is a git repository of its own, a hook commits the state files that changed.
  - It never runs programs named in that repository's settings, such as git hooks. So nothing placed in `~/.scout/.git` can run code on your machine.
  - Keep that repository's config plain: a remote named `origin`, plus your name and email. If scout refuses to commit, the next session start says why, and `/scout:status` shows what to do.
  - It refuses to commit anything that looks like a key or token.

  Scout never pushes on its own. It may ask once in a session, showing you exactly what would go, and it never pushes to a public repository.

Installing downloads the whole scout repository, but Claude Code loads only the plugin folder; the tests and developer docs never run.

## Your state

`~/.scout/` holds `state.json`, `digest.md` and `profile.json`. Between them they contain your learning goals, the paths and short summaries of the projects you let scout use, the items it tracks, and a log of its suggestions and your reactions. Two people with the same sources get different digests, by design.

These files are never committed to the scout repository. They go only to a private repository of your own, if you set one up. To keep a history, make `~/.scout/` a git repository of its own, for example:

```
git init ~/.scout
printf '*\n!.gitignore\n!state.json\n!digest.md\n!profile.json\n' > ~/.scout/.gitignore
```

Scout then commits to that private repository after every turn that changes state. If you add a remote, keep it private. Scout never commits into a repository that merely contains `~/.scout`, such as a dotfiles repository in your home directory.

## Upgrading from 0.1.0

0.1.0 was a skill you cloned and wired up by hand. Remove those pieces first, then install the plugin:

1. In `~/.claude/settings.json`, remove two things:
   - the SessionStart hook that runs `scout/check-due.sh`;
   - the scout allow rules: `Read(~/.claude/scout/**)`, `Edit(~/.claude/scout/**)`, `Write(~/.claude/scout/**)` and `Bash(bash ~/.claude/scout/validate.sh:*)`.

   None are needed for `~/.scout`: the plugin grants itself what it needs. Keep the `WebFetch`/`WebSearch` rules only if something else uses them. If you added a sandbox `allowWrite` for the repository that held your state, remove it too.
2. Remove the cloned skill: `~/.claude/skills/scout`.
3. If your own `CLAUDE.md` mentions `/scout` or `~/.claude/skills/scout/SKILL.md`, update it to `/scout:suggest` and `~/.scout/`.
4. Move your state: copy `state.json`, `digest.md` and `profile.json` from `~/.claude/scout/` to `~/.scout/`.
   - 0.1.0 committed your state into whatever repository held `~/.claude/scout`, and the plugin doesn't. Your old history stays where it was.
   - To keep a history from now on, make `~/.scout` a repository of its own (see Your state).
   - Once scout runs, delete `~/.claude/scout/`.
5. Install the plugin as above, and set "Days between suggestions" to your old value. Until you do, scout reads the value left in `profile.json` and reminds you.

If any 0.1.0 piece is still active, scout's session-start warning names it.

| 0.1.0 | 0.2.0 |
|---|---|
| `/scout` | `/scout:suggest` |
| `/scout scout` | `/scout:refresh` |
| `/scout status` | `/scout:status` |

## Uninstall

Run `claude plugin uninstall scout@claude-scout`, or remove scout in `/plugin`. That removes the plugin and its own data folder, but not your state. Delete `~/.scout/` too, unless you want to keep it, along with `~/.cache/scout/`.

## Contributing

- Branch per change, PR to `main`, keep `CHANGELOG.md` current. Developer notes are in `CLAUDE.md`; decisions are in `docs/decisions/`.
- Run the tests (`python3 -m unittest discover -s tests -t .`) and both `claude plugin validate --strict .` and `claude plugin validate --strict plugins/scout`.
- **Proposing a new source**: state its role and why it won't smuggle launch hype into the discovery role. The roles are:
  - *discovery*: broad, aggregated, recurring;
  - *corroboration*: independent hands-on voices;
  - *calibration*: periodic adoption-staged reports.

  Single-voice diaries don't qualify for discovery.
- **Gate and scoring changes are policy debates**: the PR diff of `plugins/scout/policy.md` *is* the proposal; argue it in the PR.
- Share conclusions ("X beat Y for solo devs") in discussions or notes, never your state files.

## License

MIT
