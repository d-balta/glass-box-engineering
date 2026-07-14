# ADR-002: `claims-auditor` as the witnessed worked example

**Status:** Accepted (2026-07-14)
**Deciders:** the operator
**Depends on:** ADR-000, ADR-001

## Context

A witness repo that only *describes* an operating model is a brochure. To be
credible it must show the model **operating on something real**. I needed one
concrete, self-contained artefact that the governance loop could be demonstrated
against — small enough to read in an afternoon, honest enough that its own claims
can be audited, and generic enough to contain zero private substrate.

I had already built exactly such an artefact for public release: **`claims-auditor`**
(<https://github.com/d-balta/claims-auditor>), an Apache-2.0 tool that audits the
figures a project publishes about itself. It implements four mechanisms:

- **(a) drift-gate** — a published evidence pack must match a pack faithfully
  regenerated from its pinned metrics snapshot; a cited snapshot that does not
  exist is fabricated provenance.
- **(b) false-green detector** — every gate writes a receipt; a meta-checker
  asserts reality was actually consumed (≥1 claim verified, snapshot present and
  non-empty), and distinguishes a tooling-crash red from a validator-diagnostic
  red. You cannot go green without proof the comparison ran.
- **(c) operator-degeneracy / author-coupled check** — a metric that is only
  meaningful under a single operator, or that is not meaningful at this scale,
  is red if surfaced as a health/scale claim without an explicit context flag.
- **(d) claims-ledger + fail-closed render** — every figure is substituted from
  the snapshot (no naked numbers); non-public claims are withheld unless a named
  gate is opened; the renderer refuses on any unresolved token.

## Decision

Use `claims-auditor` as this repo's **worked and dogfooded example**, two ways:

1. **As documented subject.** `docs/operating-model.md` walks the full loop
   (issue → ADR → agent dispatch → structural test → gate → reviewed merge) using
   `claims-auditor`'s own construction as the running example.
2. **As live gate on this repo.** This repo maintains its own claims ledger
   (`ledger/`) describing *itself* (e.g. its ADR count). A minimal, self-contained
   reimplementation of the four mechanisms lives at `governance/audit_ledger.py`
   and runs in CI against that ledger. The repo audits its own claims with the
   very tool it is witnessing.

The in-repo `governance/audit_ledger.py` is deliberately a **small pattern-level
reimplementation**, not a vendored copy. This keeps the witness repo runnable and
dependency-free while the fuller, better-tested tool lives in its own repository.

## Consequences

**Positive.** The claim "this governance model works" is backed by an executable
demonstration, not an assertion. What is demonstrable *at seed* is a within-run
gate RED (the CI negative-control step) and the local tamper fixtures, both of
which turn the gate red on demand. The stronger artefact — a red-then-green
*commit history* in the Actions tab (seed a broken ledger, watch CI go red, fix
it, watch CI go green, both left in history) — is the **planned first forward
action, not yet in history as of the 2026-07-14 seed** (see `SESSION-LOG.md`). It
is the single most honest artefact this repo can offer once grown forward.

**Negative.** There is now a small amount of mechanism duplicated between the two
repos. Accepted deliberately: the alternative (a cross-repo install in CI) would
couple this repo's green build to the other repo's publication state, which is
worse for a witness whose whole point is legibility. If the two ever diverge, the
standalone `claims-auditor` is canonical and this ADR is the pointer.

**Boundary.** `claims-auditor` is generic and contains no private data; that is
why it can be the public worked example. The private platform on which the
*operating model* was originally practised is never named, referenced, or
figure-quoted here. See `OPSEC-CHECKLIST.md` and the OPSEC structural test.
