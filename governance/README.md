# governance/

The executable governance for this repo. Every rule here is code that fails the
build (ADR-001). Nothing in this directory is aspirational prose.

| File | What it enforces | Mechanism |
|---|---|---|
| `check_forbidden_strings.py` | Zero private-substrate strings anywhere in the repo (OPSEC). The denylist is stored as salted SHA-256 digests only (no plaintext, no reversible encoding), so this file holds no recoverable private string and is scanned like every other file. | OPSEC invariant |
| `check_adr_ledger.py` | Every ADR is well-formed; the published ADR count matches the filesystem. | decisions-before-code |
| `audit_ledger.py` | The four claims-auditor mechanisms, run on this repo's own ledger. | (a) drift-gate · (b) false-green detector · (c) operator-degeneracy · (d) fail-closed render |
| `test_invariants.py` | pytest suite that runs all of the above **and** asserts every tamper fixture turns the gate red. | the gate's own test |
| `check_structural_invariants.py` | One-shot local runner for the non-pytest checks. | convenience |
| `pre-commit-config.example.yaml` | The same checks as a local pre-commit gate. | local gate |

## Run it

```sh
# everything, the way CI does:
python3 -m pytest governance/test_invariants.py -v

# or the individual checks:
python3 governance/check_forbidden_strings.py
python3 governance/check_adr_ledger.py
python3 governance/audit_ledger.py gate ledger/evidence-pack.json   # GREEN
python3 governance/audit_ledger.py meta-check                       # META-OK

# prove the gate can fail (negative control):
python3 governance/audit_ledger.py gate ledger/tamper/tamper-forged-sha.json  # RED, exit 1
```

## The claims-auditor mechanisms (reimplemented at pattern level)

`audit_ledger.py` is a small, dependency-free reimplementation of the four
mechanisms from <https://github.com/d-balta/claims-auditor>, wired to this repo's
own ledger so the repo audits its own claims:

- **(a) drift-gate** — the committed `ledger/evidence-pack.json` must match a pack
  faithfully re-rendered from the snapshot it pins (`ledger/metrics-YYYY-MM-DD.json`).
  A cited snapshot that does not exist is fabricated provenance. Divergent
  head_sha, gated-out set, claim-id set, or any value beyond tolerance is RED. A
  newer snapshot than the pinned one is a staleness WARN (RED under
  `--strict-freshness`).
- **(b) false-green detector** — each gate writes `generated/gate-receipt.json`.
  `meta-check` asserts reality was consumed: receipt fresh, `claims_verified ≥ 1`
  (zero verified is a FALSE GREEN — the same rule as "0 tests collected is a
  failure"), snapshot present and non-empty, faithful pack non-empty. A tooling
  crash (e.g. ImportError) is classified as "validated nothing" and fails loudly.
- **(c) operator-degeneracy** — a metric marked `single_operator` (or `DROP-HERE`,
  or a `DEFER` delivery metric) that is surfaced as a public health claim without
  `context_only: true` is RED. This is what stops an n=1 setup being dressed up as
  a team-scale signal.
- **(d) claims-ledger + fail-closed render** — every figure is substituted from the
  snapshot (no naked numbers); a missing metric key is unverifiable and fails
  closed; `public_safe: false` claims are withheld into `gated_out` and emitted
  only with `--include-gated --gate <name>`; the renderer refuses on any
  unresolved template token.
