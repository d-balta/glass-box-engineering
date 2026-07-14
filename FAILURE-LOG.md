# Failure log

Honest, append-only record of things that went wrong — bugs, wrong turns,
false starts, and gaps. A witness repo whose failure log is empty is lying. The
**uncurated history is the product**: this repo is never force-pushed, and the
mistakes stay here so the next person (or the next session) doesn't rediscover them.

**Policy**
- Append only. Never delete or soften a past entry.
- Log the failure even when it was caught by a gate — a gate catching a mistake is
  a *success of the process*, and worth recording as such.
- No blame theatre; state what happened, how it was found, and what changed.

---

## F-001 — 2026-07-14 — Catalog filename collided with the snapshot glob

**What happened.** The metric catalog was first named `metrics-catalog.json`. The
snapshot loader and the ADR-ledger check both select "the latest snapshot" with a
`metrics-*.json` glob — which also matched `metrics-catalog.json`, and (because
`c` sorts after a date) picked the *catalog* as the snapshot. The structural-check
and ADR-ledger tests failed with a type error (a catalog dict where a metric value
was expected).

**How it was found.** The governance test suite went red on the first full run —
before any of this reached a commit. The gate caught its own author.

**Fix.** Renamed the catalog to `catalog.json` so it no longer matches the
snapshot glob; updated the two references in `audit_ledger.py`. Re-ran the suite:
green.

**Lesson.** File-naming conventions that overlap a glob are a latent trap. The
snapshot glob is now only ever satisfied by real `metrics-YYYY-MM-DD.json` files.
Recorded here rather than silently squashed, per the no-curation policy.

## F-002 — 2026-07-14 — Seed head_sha is a known-untrue placeholder

**What happened / status: open, disclosed.** The seed metrics snapshot pins
`head_sha` to the all-zero sentinel, because the evidence pack is authored *before*
the first commit exists — so there is no real sha to pin yet. This is technically a
figure that is not yet backed by a real commit.

**Why it is not a lie.** It is disclosed in the snapshot's `note` field and in the
session log, and the drift-gate still enforces internal consistency (the pack's
head_sha must equal the snapshot's). The `tamper-forged-sha` fixture proves the
gate rejects a *mismatched* sha.

**Planned resolution (not yet done).** The first forward commit repins `head_sha`
to the real commit sha across the snapshot and pack, and the drift-gate enforces it
from then on. Tracked as the next session's work; recorded here so the placeholder
is never mistaken for a real pinned provenance.

<!-- Append new failures below this line. Never edit an entry above it. -->
