# glass-box-engineering

**A witness repository for an operating model: one operator directing a fleet of
AI coding agents, under governance strict enough to trust the output.**

The agents are the cheap part — anyone can rent the same models. The transferable
part is the **loop** that makes agent-directed engineering legible and honest:
decisions recorded before code, invariants encoded as tests that fail the build,
claims tied to regenerable evidence, and an uncurated failure log. This repo makes
that loop visible — a glass box you can see the machine through — and it governs
*itself* by the rules it documents.

---

## Honest scope — read this first

This is a **seed**, not a track record. Specifically:

- **n = 1.** One operator, one method, replicated here at micro-scale. This repo
  is not evidence that the method scales to a team.
- **Micro-scale.** The "metrics" this repo audits are about *this repo itself*
  (e.g. "3 ADRs"). They are floors, and they are small on purpose.
- **Seeded 2026-07-14.** This repository was created on that date. It is **not** a
  faked multi-week history. The commit history and the CI Actions history start
  here and are grown forward, in public, by the operator.
- **Not a platform.** It is documentation plus a small, real, runnable governance
  tool. It is not a product, a service, or a compliance offering.
- **Zero private substrate.** The operating model was originally practised on a
  private codebase that cannot be shown. Nothing from it appears here — no product
  name, tenant/customer names, hostnames, internal paths, collaborator handles, or
  any figure from its evidence. Every mechanism here was **reimplemented from
  scratch at pattern level**. An automated OPSEC check
  (`governance/check_forbidden_strings.py`) fails the build if a private string
  ever leaks in. See `OPSEC-CHECKLIST.md`.

If you want the overclaim-free one-liner: *this repo proves the operating model is
real and self-consistent; it does not prove it is big.*

---

## What this repo proves — and what it does not

| Proves | Does **not** prove |
|---|---|
| The loop exists and is self-consistent (the repo governs itself by it). | That it scales beyond one operator. |
| The gates genuinely fail when tampered with (see `ledger/tamper/`). | Any claim about the private project it was learned on. |
| Decisions were recorded as ADRs before code (enforced in CI). | A long public track record — this is day one. |
| Claims are tied to regenerable evidence, fail-closed. | That the published micro-metrics are impressive. |

---

## The worked example: `claims-auditor`

The governance tool this repo dogfoods is **`claims-auditor`**
(<https://github.com/d-balta/claims-auditor>) — an Apache-2.0 tool that audits the
figures a project publishes about itself. It implements four mechanisms:

- **(a) drift-gate** — a published figure must match a value regenerated from the
  metrics snapshot it pins; a cited snapshot that doesn't exist is fabricated
  provenance.
- **(b) false-green detector** — every gate writes a receipt; you cannot go green
  without proof the comparison actually ran (zero claims verified = failure).
- **(c) operator-degeneracy check** — a single-operator or not-meaningful-at-scale
  metric surfaced as health without a context flag is red.
- **(d) claims-ledger + fail-closed render** — no naked numbers; withheld claims
  stay withheld; the renderer refuses on unresolved tokens.

This repo maintains its own claims ledger under `ledger/`, describing *itself*, and
runs a small pattern-level reimplementation of those four mechanisms
(`governance/audit_ledger.py`) against it **in CI**. The repo audits its own claims
with the very tool it is witnessing (see [ADR-002](docs/adr/ADR-002-claims-auditor-as-witnessed-subject.md)).

---

## How to read this repo

1. **[docs/operating-model.md](docs/operating-model.md)** — the runbook. The full
   loop (issue → ADR → agent dispatch → structural test → evidence gate → reviewed
   merge) and the operator's judgment calls: what to intervene on, what to refuse
   to merge, and why.
2. **[docs/adr/](docs/adr/)** — the decisions, recorded before the code:
   [ADR-000](docs/adr/ADR-000-why-this-repo.md) (why this repo),
   [ADR-001](docs/adr/ADR-001-governance-as-code.md) (governance-as-code),
   [ADR-002](docs/adr/ADR-002-claims-auditor-as-witnessed-subject.md)
   (`claims-auditor` as the witnessed subject).
3. **[governance/](governance/)** — the executable gate: structural-invariant
   checks, the dogfooded auditor, the tamper fixtures, the pre-commit + CI patterns.
4. **[ledger/](ledger/)** — this repo's own claims ledger: a metrics snapshot, a
   catalog, a claims-map, the rendered evidence pack, and the tamper fixtures.
5. **[SESSION-LOG.md](SESSION-LOG.md)** / **[FAILURE-LOG.md](FAILURE-LOG.md)** — the
   honest, append-only, no-force-push history. The uncurated history is the product.
6. **[OPSEC-CHECKLIST.md](OPSEC-CHECKLIST.md)** — the pre-publish discipline that
   keeps the private substrate out.

---

## Run the gate yourself

```sh
# the whole governance suite, the way CI runs it:
python3 -m pytest governance/test_invariants.py -v

# the honest evidence pack passes:
python3 governance/audit_ledger.py gate ledger/evidence-pack.json   # GATE GREEN
python3 governance/audit_ledger.py meta-check                       # META-OK

# and the gate provably fails on a tampered pack:
python3 governance/audit_ledger.py gate ledger/tamper/tamper-forged-sha.json  # RED (exit 1)
```

The same checks run on every push in
[`.github/workflows/ci.yml`](.github/workflows/ci.yml). A red gate blocks the merge.

---

## Licence

- **Documentation** (this file, `docs/`, the ADRs, the logs) — Creative Commons
  Attribution 4.0 (CC-BY-4.0). See [`LICENSE-docs`](LICENSE-docs).
- **Code** (`governance/`) — Apache License 2.0. See [`LICENSE`](LICENSE). The
  governance code is generic and free to reuse; the fuller tool it mirrors,
  `claims-auditor`, is Apache-2.0 in its own repository.

Built by [d-balta](https://github.com/d-balta). Seeded 2026-07-14 and grown forward
in public.
