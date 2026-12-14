# Proposal

## Why

Scout's traction gate is only as good as its sources, and a source fails without any sign. AINews's old
feed kept answering HTTP 200 for three months after it froze on 2026-09-09, and nothing told the user.
Fetching is also done by the model through WebFetch, which needs a grant per domain and spends tokens
on a predictable job. Work package 3 of `docs/plugin-release-brief.md`.

## What Changes

- **A source check**: a stdlib Python check of each source for reachability, parseability, dating and
  freshness for its cadence. It also measures window depth and archive presence, and checks discovery
  sources together: at least two, plus their measured overlap of outbound links. The verdict is pass,
  warn or fail. It runs at onboarding, when the source list changes, and daily after the fetch.
- **A `snapshot` source kind** for "current state" listings such as GenAI PM (maintainer's decision,
  2026-12-09). Undated entries warn instead of failing. A snapshot is frozen, and fails, when its set of
  item links has not changed for 14 days. Sightings from it are dated by fetch date. A test asserts that
  the default profile produces no warning line.
- **Failure reporting**: one `Scout warning:` line per failing source, by display name, with the reason
  and what to do. Lines are subject to the session-start budget and shown once a day. Warnings that are
  not failures go to `/scout:status` only.
- **A feed-fetching hook** runs once a day, asynchronously at session start. It writes a cache of
  normalised entries to `~/.cache/scout/`: stripped text up to 20 KB plus outbound links per entry.
  TLDR is read through its dated issue pages, because its RSS items carry no text. When the fetch is
  done, Claude gets a fixed "fetch complete" notice, and the refresh runs after it.
- **Hardened fetching**:
  - only the default hosts and hosts the user lists in a plugin setting, re-checked on every redirect
    hop;
  - public addresses only, including IPv6 forms that embed IPv4;
  - GET, no credentials, size and time caps.
  The manifest declares the default hosts in `network.hosts`.
- **Two plugin settings**: feed fetching on or off (default on, announced once to upgraders), and extra
  feed hosts. With fetching off, hooks make no network request and the refresh uses WebFetch.

## Capabilities

### New Capabilities

- `source-check`: per-source and cross-source checks, source kinds, verdicts and failure reporting.
- `feed-fetch`: background fetching into a local cache, its limits and hardening, and how the refresh
  uses it.

### Modified Capabilities

- `user-settings` (from `plugin-packaging`): adds the fetching switch and the extra-hosts list. This is
  an ADDED delta, so it archives after `plugin-packaging`.

## Impact

- New:
  - `plugins/scout/hooks/fetch_feeds.py` (SessionStart, async);
  - `plugins/scout/scout_check/`;
  - parsers for RSS, Atom, JSON Feed, the GenAI PM listing and TLDR issues;
  - a PostToolUse branch that runs the check when sources change;
  - synthetic and recorded fixtures.
- Policy: the refresh reads the cache first, waits for the fetch-complete notice, and treats cached
  text as untrusted data. The refresh skill's WebFetch grants remain for the fallback.
- `profile.json.sources[]` gains an optional `kind` (`feed` default, or `snapshot`) and a `parser`. The
  GenAI PM default becomes `kind: snapshot`.
- README: what is fetched, from where, how often, the off switch, and that a configured proxy weakens
  the address checks. CHANGELOG. Lands after `plugin-packaging`, and `gap-backfill` builds on it.
