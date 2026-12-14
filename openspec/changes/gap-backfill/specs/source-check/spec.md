# Spec Delta

## ADDED Requirements

### Requirement: Configured archives are verified
For each source with an `archive`, the check SHALL fetch one archive page for a recent date or offset and
verify that it is reachable, parseable and dated. A broken archive SHALL make the source warn, not fail,
because the live feed still works.

#### Scenario: Archive endpoint changed
- **WHEN** Latent Space's paged archive answers 404
- **THEN** the source warns with "archive not reachable: gaps beyond 14 days cannot be backfilled"

#### Scenario: Archive healthy
- **WHEN** the archive page parses into dated entries
- **THEN** the report shows the archive as working and how far back it was probed
