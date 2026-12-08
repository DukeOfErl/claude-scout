# Design

## Context

Builds on `plugin-packaging`: the hook package, the hook record in `${CLAUDE_PLUGIN_DATA}`,
`userConfig`, and the `PostToolUse` `Write|Edit` hook. Observed on 2026-12-08 (curl, no auth):

| Source | Response | Entries | Dates |
|---|---|---|---|
| `tldr.tech/api/rss/ai` | RSS, 7.8 KB | 20 | dated, oldest 2026-11-10 (~4 weeks); items link to dated `tldr.tech/ai/YYYY-MM-DD` pages |
| `latent.space/feed` | RSS, 826 KB | 20 | dated, 2026-11-25 … 12-08 (~2 weeks) |
| `genaipm.com/wiki/tools?sort=recent` | HTML, 519 KB | ~300 tool links | **undated**: only 8 ISO dates on the page, all inside prose ("released … on 2026-11-18"), none per entry |

This matches the brief's 2026-11-10 measurements. The GenAI PM row is a conflict in the brief: under
its rule "undated feed → FAIL", **the default discovery source fails its own check**. It is unresolved
and needs the maintainer's decision (D2).

## Goals / Non-Goals

**Goals:** a check whose fail verdicts are proven to fire; daily fetching with no grants; an unsandboxed
fetcher that a model-written `profile.json` cannot point at arbitrary or internal addresses.

**Non-Goals:** backfill and archive semantics (`gap-backfill`). Judging editorial quality: the source
fitness check at onboarding stays a model judgment.

## Decisions

### D1. One check module, three triggers
`scout_check` is a stdlib package with a CLI (`python3 -m scout_check --json`) and a function the hooks
call. It gets entries from an injected fetcher, which is live or reads recorded fixtures, so tests never
touch the network.

| Trigger | Runner | Output |
|---|---|---|
| Onboarding and source change | the `PostToolUse` hook, synchronously, 20 s total budget, parallel fetches | `additionalContext` for Claude, yellow `systemMessage` for fails |
| Daily | `fetch_feeds.py`, on the entries it just fetched (no second fetch) | result file, reported at the next SessionStart |
| Manual | developer CLI | stdout |

Change detection compares a hash of `profile.json.sources` with the one in the hook record.

### D2. Parsers: RSS 2.0, Atom, JSON Feed, and named HTML extractors
Generic feed formats are parsed with `xml.etree` and `json`. An HTML source needs a named extractor
shipped in the plugin. The first is `genaipm-listing`, selected by `profile.json.sources[].parser`.
A user's HTML page without an extractor fails as "not a feed (no parser)". The fix offered is to use the
site's RSS. **Pending decision (changes the spec):** the GenAI PM listing has no per-entry dates
(Context). The options are:
- (a) Keep the brief's rule. GenAI PM fails, so it leaves the default discovery set or moves to
  corroboration.
- (b) Add a `snapshot` source kind, a "current state" listing for which undated means warn ("cannot
  backfill, cannot measure cadence"). Its sightings are dated by fetch date, as they are today.
- (c) Date GenAI PM entries from its per-item detail pages. That costs one fetch per new item.

The spec as written is (a). It changes before coding if (b) or (c) is chosen.

### D3. Thresholds
Fail and warn thresholds are as in the spec. The overlap warning threshold is **calibrated, not guessed**:
task 2.2 records ten daily fixtures of the three defaults and measures overlap. The threshold is set
below the observed minimum, and the value and its evidence go into the ADR.

### D4. Fetcher hardening (the hook runs outside the sandbox)
- Allowed hosts: the built-in default hosts (`genaipm.com`, `latent.space`, `tldr.tech`,
  `huggingface.co`) plus the `extra_feed_hosts` setting. `profile.json` is model-writable, and the
  settings are not (`settings.json` is protected from the sandboxed model). So adding a host needs a
  user act in `/config`, and a prompt-injected model cannot make the hook fetch an arbitrary host.
- Every resolved address must be public (`ipaddress` `is_global`), checked again on each redirect
  (at most 3). The connection goes to the checked IP, so a DNS rebind between check and connect has no
  effect. Only `http` and `https`; GET; no cookies, no auth headers. User-Agent `scout-plugin/<version>`.
  10 s per request, 5 MB cap.
- Query strings are allowed, since feeds use them, but only on approved hosts. That limits exfiltration
  through URL parameters to hosts the user approved.

### D5. Cache shape
`${CLAUDE_PLUGIN_DATA}/cache/<source>/<YYYY-MM-DD>.json` holds
`{fetched_at, url, status, entries: [{title, link, date|null, excerpt}]}`. The excerpt is plain text,
at most 500 characters, with markup stripped. Seven days are kept. Storing normalised entries
instead of raw pages keeps markup and scripts out of the model's context and cuts the 826 KB feed to a
few KB. Cached text is still untrusted: the policy keeps treating source content as data, as it does
with WebFetch output today.

### D6. Async SessionStart
`fetch_feeds.py` is registered with `async: true`. Async hook output is not relied on: results go to
files, and the next synchronous SessionStart reports fails. A failure found in the morning is therefore
reported at the next session start, not at once. This is accepted, and the README states it.

### D7. Repeat suppression
The hook record keeps `{source: last_reported_date}`. A failing source is reported at most once per
day. A source that recovers is cleared, and its recovery is reported once in `/scout:status`, not as a
yellow line.

## Risks / Trade-offs

- [GenAI PM fails its own check] → D2 makes this a decision taken before coding.
- [Feed formats drift] → a parser fails loudly as "no entries parsed", which is the point. Fixtures are
  re-recorded when a real feed changes.
- [Synchronous check slows the onboarding turn] → 20 s budget, parallel fetches, and a source that
  times out is reported as unreachable.
- [Fetching is now silent background network activity] → the README states hosts and cadence, the
  default is on, and the switch is offered at install.
- [The refresh's WebFetch grants stay] → they are needed for the fallback. They are removed only if
  telemetry later shows the fallback unused, which is out of scope here.

## Open Questions

- Whether the HF daily-papers corroboration source should be fetched by the hook too. It is
  concepts-only and low volume. The default is yes, under the same host rules. If it is not, nothing in
  the specs changes.
