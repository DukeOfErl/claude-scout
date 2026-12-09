# Spec Delta

## Purpose

Fetches scout's sources in the background so the daily refresh reads a local cache. Predictable fetching
then needs no per-domain grant and no model tokens, and the fetcher cannot be steered to hosts the user
did not approve.

## ADDED Requirements

### Requirement: Daily background fetch
When fetching is on, a session-start hook SHALL fetch every fetchable source at most once per day. It
SHALL run asynchronously, so session start does not wait.

#### Scenario: First session of the day
- **WHEN** a session starts and the cache is older than one day
- **THEN** the sources are fetched in the background and the session is usable at once

#### Scenario: Second session the same day
- **WHEN** a session starts and today's cache exists
- **THEN** nothing is fetched

### Requirement: Fetch completion is announced to Claude, not to the user
When the fetch finishes, the hook SHALL give Claude one fixed line saying the fetch is complete. That
line SHALL contain no text taken from a source. The hook SHALL show the user nothing.

#### Scenario: Refresh waits for the fetch
- **WHEN** a refresh is due and the fetch is still running
- **THEN** Claude starts the refresh after the completion line arrives, not before

### Requirement: Cache holds normalised entries
For each entry, the cache SHALL store the title, the link, the date (or none), plain text stripped of
markup and control characters up to 20 KB, and the outbound links. It SHALL also record the fetch time
and status per source. For TLDR AI, the entry text SHALL come from the dated issue page that the feed
item points to.

#### Scenario: Large feed
- **WHEN** a feed of 800 KB is fetched
- **THEN** the cache holds its entries as plain text within the cap, with their outbound links and no markup

#### Scenario: TLDR item without text
- **WHEN** a TLDR RSS item has an empty description
- **THEN** its cached text and links come from the item's dated issue page

### Requirement: Only approved hosts, on every hop
The hook SHALL fetch only `http`/`https` URLs whose host is a default source host or one listed in the
extra-hosts setting. Every redirect hop SHALL be checked against the same list.

#### Scenario: Source host not approved
- **WHEN** `profile.json` lists a source at `example.org` and the setting does not include it
- **THEN** it is not fetched, and the check reports "host not approved"

#### Scenario: Open redirect on an approved host
- **WHEN** an approved host redirects to an unapproved host
- **THEN** the fetch is abandoned and recorded as refused

### Requirement: Only public addresses
The hook SHALL refuse any address that is not globally routable, after every DNS resolution and redirect.
This includes IPv6 forms that embed an IPv4 address (NAT64, 6to4, Teredo, IPv4-mapped), which are judged
by the embedded address. It SHALL send no cookies or credentials, use GET only, and cap response size
and time.

#### Scenario: Redirect to the metadata address
- **WHEN** an approved host redirects to `http://169.254.169.254/`
- **THEN** the fetch is abandoned and recorded as refused

#### Scenario: NAT64-embedded private address
- **WHEN** an approved host resolves to `64:ff9b::a9fe:a9fe`
- **THEN** the address is judged as 169.254.169.254 and refused

### Requirement: Refresh reads the cache first
The refresh SHALL read today's cache for each source. It SHALL fall back to WebFetch only when fetching
is off, or when a source's cache entry is missing or stale, and it SHALL say which sources it fetched
itself.

#### Scenario: Cache fresh
- **WHEN** the refresh runs and every source has today's cache
- **THEN** it makes no WebFetch call for the sources

### Requirement: Off switch and disclosure
With fetching off, the hooks SHALL make no network request. The README SHALL describe what is fetched,
from where, how often, how to turn it off, and that a configured proxy limits the address checks.

#### Scenario: Fetching off
- **WHEN** the setting is off and a session starts
- **THEN** no hook opens a network connection
