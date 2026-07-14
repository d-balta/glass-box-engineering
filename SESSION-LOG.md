# Session log

An append-only record of the working sessions that grew this repo. The point of a
witness repo is that its history is legible and honest, so this log is uncurated
and this repo is **never force-pushed** — mistakes stay visible, in the log and in
the git history.

**Policy**
- Append only. New sessions go at the bottom.
- No force-push, no history rewrite, no squashing away a bad afternoon.
- Each entry states what was actually done, not what was intended. Narrated
  outcomes ("this merged", "this passed") are only recorded once verified.
- Dates are real. History is not fabricated or back-dated.

---

## Session 1 — 2026-07-14 — Seeding

**Operator:** d-balta (single operator).
**Goal:** stand up the witness repo as an honest seed.

**What was done.**
- Wrote the first three ADRs *before* the governance code they justify
  (ADR-000 why-this-repo, ADR-001 governance-as-code, ADR-002 claims-auditor as
  the witnessed subject). Decisions-before-code, practised on the repo itself.
- Built the executable governance under `governance/`: the OPSEC forbidden-string
  check, the ADR-ledger integrity check, and a small pattern-level reimplementation
  of the four `claims-auditor` mechanisms (`audit_ledger.py`) wired to this repo's
  own claims ledger.
- Authored the repo's own claims ledger under `ledger/` — a metrics snapshot, a
  catalog, a claims-map, and the rendered evidence pack — describing *this repo*
  (3 ADRs, 6 structural checks, 0 private-substrate strings, 1 operator as a
  context-only metric).
- Added four tamper fixtures (`ledger/tamper/`) and the test suite that asserts
  each one turns the gate red. Verified locally: the honest pack is GREEN, the
  meta-check is OK, and all four tampers are RED.
- Wrote the runbook (`docs/operating-model.md`), the honest-scope README, this log,
  the failure log, and the OPSEC checklist.

**Honest caveats recorded at seed time.**
- The metrics snapshot pins `head_sha` to the all-zero sentinel, because the pack
  is authored *before* the first commit exists. The first forward commit repins it
  to the real sha; the drift-gate enforces it from then on. This is disclosed in
  the snapshot's `note` field rather than faked.
- This is n = 1, micro-scale, seeded today. No multi-week history is implied.

**Planned first forward action (not yet done as of this seed).**
- Deliberately introduce a broken ledger entry, push it, and let CI go **red** in
  the Actions tab; then fix it and let CI go **green** — leaving both runs in the
  public history as the most honest possible demonstration that the gate is live.
  This is the intended next step; it is recorded here as a plan, not claimed as
  done.

<!-- Append new sessions below this line. Never edit an entry above it. -->
