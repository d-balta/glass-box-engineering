# ADR-001: Governance encoded as code, not prose

**Status:** Accepted (2026-07-14)
**Deciders:** the operator
**Depends on:** ADR-000

## Context

An agent fleet is fast and tireless and will confidently do the wrong thing at
scale. The bottleneck in agent-directed engineering is not generation; it is
**trust** — knowing that what was produced is correct, honest, and safe to ship.
Prose governance ("we always write ADRs", "we don't leak customer data", "we
verify our claims") does not survive contact with velocity. Nobody re-reads a
CONTRIBUTING.md at 2am. The only governance that holds is governance a machine
enforces on every commit.

So the question this ADR settles is: **how is governance represented in this
repo?** Three options were on the table.

- **Option A — prose norms.** A written policy, human-reviewed. Cheapest to
  write; worthless under load; degrades silently.
- **Option B — external policy engine.** A heavyweight admission/policy service.
  Powerful, but adds an operational dependency, a failure-open risk, and a lot of
  substrate for a single-operator micro-repo. Wrong altitude here.
- **Option C — structural-invariant tests + a fail-closed evidence gate, run in
  CI.** Governance is ordinary code in the repo: small Python checks that exit
  non-zero, wired into `.github/workflows/ci.yml` and a pre-commit config.

## Decision

Adopt **Option C**. Every governance rule in this repo is an executable check
that fails the build:

1. **OPSEC invariant** — `governance/check_forbidden_strings.py` fails if any
   private-substrate string appears anywhere in the repo. This is the
   non-negotiable one (ADR-000).
2. **ADR-ledger invariant** — `governance/check_adr_ledger.py` fails if any ADR
   is malformed, or if the published ADR count drifts from the filesystem truth.
   Decisions-before-code is thereby enforced, not merely encouraged.
3. **Evidence gate** — `governance/audit_ledger.py` implements the four
   claims-auditor mechanisms (ADR-002) and fails if any public figure diverges
   from regenerated reality, if a withheld claim leaks, if a single-operator
   metric is dressed up as health, or if the gate itself did not actually run
   (the false-green detector).
4. **The gate is proven, not asserted** — `ledger/tamper/` holds four fixtures,
   each a deliberately corrupted evidence pack. The test suite asserts each one
   turns the gate **red**. A gate that cannot be shown to fail is not a gate.

All four are invoked by both `.github/workflows/ci.yml` (the visible gate) and
`governance/pre-commit-config.example.yaml` (the local gate).

## Consequences

**Positive.** Governance is legible (you read the check), version-controlled,
diffable, and impossible to skip silently — a red check blocks the merge. The
repo can therefore make a stronger claim than "we have a policy": it can point at
a CI run.

**Negative / cost.** Checks are code and can have bugs; a wrong check is a false
sense of safety. Mitigation: the tamper fixtures are the checks' own tests — the
gate is exercised against known-bad input on every CI run, so a check that has
gone inert is caught (this is mechanism b, the false-green detector, applied
reflexively).

**Explicitly rejected.** External policy engines (Option B) — over-scaled for
n = 1 and would add a runtime dependency this witness repo does not need. If this
method were ever run at real team scale, that trade-off would be revisited in a
new ADR; it is not reopened here.

**Scope honesty.** These checks govern *this* repo. They are a demonstrated
pattern, not a compliance product.
