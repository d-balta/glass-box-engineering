# The operating model

One operator directing a fleet of AI coding agents, under a governance loop
strict enough that the output can be trusted. This document is the runbook for
that loop. It is written at pattern level and uses the public `claims-auditor`
tool (<https://github.com/d-balta/claims-auditor>) as its running example. No
private project is named or referenced anywhere.

The single most important idea: **the agents are cheap; trust is the bottleneck.**
Anyone can rent the same models. The value is the loop that turns fast, confident,
occasionally-wrong generation into something a reviewer can sign off. Everything
below exists to make correctness, honesty, and safety **legible** — checkable by a
machine, not taken on faith.

---

## The loop

```
  ┌────────┐   ┌─────┐   ┌────────────────┐   ┌──────────────────┐   ┌──────┐   ┌────────────────┐
  │ issue  │──▶│ ADR │──▶│ agent dispatch │──▶│ structural test  │──▶│ gate │──▶│ reviewed merge │
  └────────┘   └─────┘   └────────────────┘   └──────────────────┘   └──────┘   └────────────────┘
       ▲                                                                              │
       └──────────────────────── operator judgment at every arrow ────────────────────┘
```

### 1. Issue — frame the work, not the solution

Every change starts as a written issue: what problem, for whom, what "done" looks
like. Hotfixes included — an incident still gets an issue, so the log is complete.
The issue is where acceptance criteria live before any code exists.

*Operator judgment:* if the issue can't be stated crisply, it is not ready to
dispatch. Vague issues produce vague agent output at high speed, which is the
worst thing an agent fleet can do.

### 2. ADR — record the decision before the code

Any non-trivial design choice is written as an Architecture Decision Record
**before** implementation, with the options considered and the options rejected.
The ADR is the immutable record; a later change of mind is a new ADR that
supersedes, never an edit-in-place. In this repo `governance/check_adr_ledger.py`
fails the build if an ADR is malformed or if the published ADR count drifts from
the filesystem — decisions-before-code is enforced, not merely encouraged.

*Worked example:* `claims-auditor`'s four mechanisms each trace to a decision:
"a cited snapshot that does not exist is fabricated provenance" (drift-gate),
"zero claims verified is a false green" (false-green detector), and so on. The
decision came first; the code implements it.

*Operator judgment:* the ADR is where the operator does the thinking the agent
cannot be trusted to do — the trade-offs, the rejected options, the forward
dependencies. An agent can draft an ADR; the operator owns accepting it.

### 3. Agent dispatch — hand a bounded task to the fleet

With the issue and ADR in place, work is dispatched to one or more agents, each
in an isolated working tree so parallel work does not collide. A dispatch is
bounded: one task, one branch, clear acceptance criteria carried from the issue.

*Operator judgment — what to intervene on:*
- **Scope drift.** An agent that starts "improving" adjacent code is redirected or
  stopped. The blast radius of a dispatch is the operator's responsibility.
- **Confident wrongness.** Agents narrate success. A summary that says a thing
  merged, passed, or was verified is treated as *narration, not evidence* until
  the operator confirms it against reality (the file exists; the gate is green).
- **Repeated failure.** After a few failed attempts on the same operation, the
  operator stops the retry loop and reconsiders the approach rather than letting
  the agent grind.

### 4. Structural test — encode the invariant so it can't regress

The invariant that the change must preserve is written as a test that fails the
build — not as a comment, not as a review checklist item. If a class of bug was
found once, a structural test is added so it cannot come back silently. In this
repo the structural tests live in `governance/`; the OPSEC test (no private
substrate) is the load-bearing one.

*Worked example:* `ledger/tamper/` holds four deliberately-corrupted evidence
packs. The test suite asserts each one turns the gate red. **A gate that cannot
be shown to fail is not a gate** — so the gate is tested against known-bad input
on every run.

### 5. Gate — prove the claims against regenerable evidence

Before anything is presented as done or true, its claims are checked against
regenerated reality. This repo's evidence gate (`governance/audit_ledger.py`)
implements the four `claims-auditor` mechanisms on the repo's own claims ledger:

- **(a) drift-gate** — a published figure must match a value re-derived from the
  metrics snapshot it pins; a cited snapshot that doesn't exist is fabricated
  provenance.
- **(b) false-green detector** — the gate writes a receipt and a meta-checker
  asserts the comparison actually ran (≥ 1 claim verified; snapshot present). You
  cannot go green by doing nothing. A tooling crash is "validated nothing" and
  fails loudly, distinct from a validator diagnostic.
- **(c) operator-degeneracy** — a single-operator or not-meaningful-at-this-scale
  metric surfaced as health without an explicit context flag is red. This is the
  honesty valve: it makes it structurally impossible to dress up n=1 as scale.
- **(d) fail-closed render** — every figure is substituted from the snapshot (no
  naked numbers); withheld claims stay withheld unless a named gate is opened; the
  renderer refuses on any unresolved token.

*Operator judgment — what to refuse to merge:*
- **A red gate, always.** No exceptions, no "we'll fix it after". A red evidence
  gate means a claim is unbacked; that ships nothing.
- **A green gate with a stale receipt or zero claims verified.** Green-by-abstention
  is a false green; the meta-check exists precisely to catch it.
- **Any figure the operator can't personally trace** to a snapshot value. If the
  provenance isn't legible to a human, it isn't ready.
- **Any OPSEC hit.** The one non-negotiable refusal (see `OPSEC-CHECKLIST.md`).

### 6. Reviewed merge — a human owns the decision to ship

The merge is a human act. The operator reads the diff, confirms the gates are
green on the actual commit (not on a narrated summary), and merges. History is
append-only: **no force-push, ever.** Mistakes stay in the log — the uncurated
history *is* the product (see `FAILURE-LOG.md`).

---

## Why this is honest and not a Potemkin process

Two failure modes make a governance story fake:

1. **Gates that never fail.** Mitigated by the tamper fixtures: the gate is proven
   red on known-bad input every CI run. A gate that has gone inert is caught.
2. **Green-by-abstention.** Mitigated by the false-green detector: a gate that
   verified nothing is a failure, exactly like a test run that collected zero
   tests. Reality must be consumed for the build to pass.

And the scope is stated plainly, in the README and in every claim's caveat: this
is **n = 1, micro-scale, seeded 2026-07-14.** The operating model is real and
self-consistent here. Whether it scales to a team is not something one seeded
witness repo can prove, and this repo does not claim it.

---

## Operator judgment, distilled

The parts of this loop a machine cannot do — the reason there is still an operator:

| Situation | The call |
|---|---|
| Issue is vague | Don't dispatch. Sharpen it first. |
| Agent drifts scope | Redirect or stop. Blast radius is yours. |
| Agent narrates success | Verify against reality before believing it. |
| Same op fails 3× | Stop retrying. Reconsider the approach. |
| Gate is red | Refuse to merge. No exceptions. |
| Gate is green but receipt is stale / 0 verified | Treat as red. It proved nothing. |
| A figure has no traceable snapshot | Don't publish it. |
| Any private-substrate string appears | Hard stop. Fix before anything else. |
| A mistake shipped | Log it in `FAILURE-LOG.md`. Never rewrite history. |
