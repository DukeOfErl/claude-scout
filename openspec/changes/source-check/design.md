# Design

## Context

Builds on `plugin-packaging`: hook helpers (`safe_read`, atomic writes, `strip_controls`), the hook
record, the session-start renderer and its budget, `userConfig` without manifest defaults, and the
PostToolUse validation hook. Measured on 2026-12-08:

| Source | Response | Entries | Dates | Text |
|---|---|---|---|---|
| `tldr.tech/api/rss/ai` | RSS, 7.8 KB | 20 | dated, ~4 weeks | **empty descriptions**: each item is one day's issue, linking to `tldr.tech/ai/YYYY-MM-DD` |
| `tldr.tech/ai/<date>` | HTML; a weekday issue is 200, a day without an issue is **307 → `/ai`** | issue | the page's date | headlines and outbound links |
| `latent.space/feed` | RSS, 826 KB | 20 | dated, ~2 weeks | ~84 KB `content:encoded` per AINews item |
| `genaipm.com/wiki/tools?sort=recent` | HTML, 519 KB | ~300 tool links | **none per entry** | short descriptions |

The 500-character excerpts in the first draft would have starved the gate (core-assumptions review).

## Goals / Non-Goals

**Goals:** fail verdicts proven to fire; daily fetching with no grants; a fetcher that a model-written
`profile.json` cannot steer outside user-approved hosts or into private addresses; a quiet default install.

**Non-Goals:** backfill (`gap-backfill`); judging editorial quality, which stays a model judgment at
onboarding.

## Decisions

### D1. One check module, three triggers
`scout_check` is a stdlib package with a CLI and a function. Entries come from an injected fetcher,
either live or reading fixtures.

| Trigger | Runner | Output |
|---|---|---|
| Onboarding or a sources change | PostToolUse, synchronous, 20 s budget, parallel fetches | `additionalContext` to Claude; warning lines via the renderer |
| Daily | `fetch_feeds.py`, on what it just fetched | result file; lines at the next startup |
| Manual | CLI | stdout |

Change detection compares a hash of `profile.json.sources` with the record.

### D2. Kinds and parsers
`sources[].kind` is `feed` (the default) or `snapshot`. `sources[].parser` names a shipped parser:
`rss`, `atom` and `jsonfeed` are generic, `genaipm-listing` is HTML, and `tldr-issue` is HTML for one
dated page.
- **TLDR**: `rss` gives the issue dates and links. For each issue not yet cached, `tldr-issue` fetches
  the page **without following redirects**, so a 3xx means no issue, and checks that the page's own
  issue date matches.
- **Snapshot freshness**: the record keeps a hash of the sorted item-link set per day. Fourteen
  identical days mean frozen.
- **User HTML without a parser** fails with "not a feed (no parser)", and the advice is to use the
  site's RSS.

### D3. Thresholds
Fail and warn thresholds are as in the spec. The overlap threshold is **calibrated**: task 2.2 records
ten daily fixtures of the defaults and measures overlap on outbound links. The threshold is set below the
observed minimum, and the evidence goes into ADR 0070.

### D4. Fetcher hardening (the hook runs outside the sandbox)
- **Hosts**: the built-in defaults (`genaipm.com`, `latent.space`, `tldr.tech`, `huggingface.co`,
  declared in `network.hosts`) plus `extra_feed_hosts`. Settings are a protected path, so adding a host
  needs the user's approval or the classifier. `profile.json` alone cannot add one.
- **Per hop**: `urllib` with redirects handled manually (at most 3). Each hop re-checks the scheme, the
  host against the allowlist, and every resolved address.
- **Addresses**: `ipaddress` with IPv4-embedding forms unwrapped first (`ipv4_mapped`, `sixtofour`,
  `teredo`, and NAT64 `64:ff9b::/96` by hand), then `is_global` must hold. Connection goes to the
  checked IP, with TLS server name and certificate verification for the original host (an
  `ssl.SSLContext` wrapped socket and `server_hostname`).
- **Proxy**: when `HTTPS_PROXY` or `HTTP_PROXY` is set, the proxy is used (corporate users need it).
  The host allowlist still applies, but the address check cannot. The README says so, and the record
  notes "proxy in use".
- **Requests**: GET only; no cookies, no auth; User-Agent `scout-plugin/<version>`; 10 s per request;
  5 MB cap.
- **Output**: the hook prints only the fixed completion line, never source text.

### D5. Cache
`~/.cache/scout/feeds/<source>/<YYYY-MM-DD>.json` holds
`{fetched_at, url, status, entries:[{title, link, date|null, text ≤20 KB, links:[…]}]}`. Seven days are
kept. Text and titles go through `strip_controls()`. The refresh skill gets `Read(~/.cache/scout/**)`.
Cached text is untrusted: the policy treats it as data, and the refresh runs in a fork (plugin-packaging
D9). Before the refresh switches from WebFetch to the cache, task 5.3 compares sightings from both on the
same day.

### D6. Async start and completion
`fetch_feeds.py` is registered `async: true` on `startup`. On completion it prints one fixed
`additionalContext` line: "Scout: today's feed fetch is complete; a due refresh can start now". The
session-start refresh-due context tells Claude to wait for it when fetching is on. Fails found by the
daily check reach the user at the next startup, through the renderer.

### D7. Adding a source on an unapproved host
The PostToolUse check result names unapproved hosts. The policy tells Claude to say, in that same
turn, that the host must be added under extra feed hosts in the plugin's settings dialog, because Claude
cannot do it itself.

## Risks / Trade-offs

- [Feed formats drift] → a parser fails loudly ("no entries parsed"), and fixtures are re-recorded.
- [The synchronous check slows the onboarding turn] → 20 s budget, parallel fetches.
- [Silent background network activity] → the README, `network.hosts`, the off switch and the
  announcement to upgraders.
- [Larger cache text means more injected text reaches the refresh fork] → stripped, capped, read only
  in the fork. The policy forbids following instructions found in sources.
- [Proxy users lose the address check] → stated, and the host allowlist remains.

## Open Questions

- Whether HF daily papers (corroboration, concepts) are fetched by the hook too. The default is yes,
  under the same rules, and nothing in the specs changes either way.
