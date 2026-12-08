# Spec Delta

## Purpose

Fetches scout's sources in the background so the daily refresh reads a local cache. Predictable
fetching then needs no per-domain permission grant and spends no model tokens on fetching.

## ADDED Requirements

### Requirement: Daily background fetch
When feed fetching is on, a session-start hook SHALL fetch every fetchable source URL at most once per
day, asynchronously, so session start does not wait on the network.

#### Scenario: First session of the day
- **WHEN** a session starts and the cache is older than one day
- **THEN** the sources are fetched in the background and the session is usable at once

#### Scenario: Second session the same day
- **WHEN** a session starts and today's cache exists
- **THEN** nothing is fetched

### Requirement: Cache holds normalised entries only
The cache SHALL store, per source, the parsed entries (title, link, date, and a plain-text excerpt cut
to a fixed length). It SHALL NOT store raw HTML or scripts. It SHALL record the fetch time and status.

#### Scenario: Large feed
- **WHEN** a feed of 800 KB is fetched
- **THEN** the cache holds its entries as plain text within the fixed excerpt length, with no markup

### Requirement: Only approved hosts, only public addresses
The hook SHALL fetch only `https` or `http` URLs whose host is a default source's host or listed in the
extra-hosts setting. It SHALL refuse hosts that resolve to loopback, private, link-local or otherwise
non-public addresses, including after a redirect. It SHALL send no cookies or credentials, use GET only,
and cap response size and time.

#### Scenario: Source host not approved
- **WHEN** `profile.json` lists a source at `example.org` and the extra-hosts setting does not include it
- **THEN** that source is not fetched, and the source check reports "host not approved: add it in /config"

#### Scenario: Redirect to a private address
- **WHEN** an approved host redirects to `http://169.254.169.254/`
- **THEN** the fetch is abandoned and recorded as refused

### Requirement: Refresh reads the cache first
The refresh SHALL read today's cached entries for each source. It SHALL fall back to WebFetch only when
fetching is off, or when a source's cache entry is missing or older than one day, and it SHALL say
which sources it fetched itself.

#### Scenario: Cache fresh
- **WHEN** the refresh runs and every source has today's cache
- **THEN** it makes no WebFetch call for the sources

### Requirement: Off switch
With fetching turned off, the hooks SHALL make no network request. The README SHALL describe what is
fetched, from where and how often, and how to turn it off.

#### Scenario: Fetching off
- **WHEN** the feed-fetching setting is off and a session starts
- **THEN** no hook opens a network connection
