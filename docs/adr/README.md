# Architecture Decision Records

This repo records its decisions as ADRs from commit one — the discipline it
documents, practised on itself (ADR-000). ADRs are immutable once accepted; a
changed decision is a new ADR that supersedes the old, never an edit-in-place.

`governance/check_adr_ledger.py` fails the build if any ADR is malformed or if
the count here drifts from the published figure in `ledger/`.

| ADR | Title | Status |
|---|---|---|
| [ADR-000](ADR-000-why-this-repo.md) | Why this repository exists | Accepted 2026-07-14 |
| [ADR-001](ADR-001-governance-as-code.md) | Governance encoded as code, not prose | Accepted 2026-07-14 |
| [ADR-002](ADR-002-claims-auditor-as-witnessed-subject.md) | `claims-auditor` as the witnessed worked example | Accepted 2026-07-14 |

## Format

Each ADR has: a `**Status:**` line, and `## Context`, `## Decision`,
`## Consequences` sections (MADR-style). Options considered and options rejected
are stated in the body so the record is legible to someone who was not in the
room — because for a single-operator project, there is no room.
