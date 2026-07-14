#!/usr/bin/env python3
"""One-shot local runner for every governance invariant.

Runs, in order:
  1. OPSEC forbidden-strings check
  2. ADR-ledger integrity check
  3. claims drift-gate on the committed evidence pack (writes a receipt)
  4. false-green meta-check

Exits non-zero if any check fails. Convenience wrapper for local use; CI runs the
same checks as separate, individually-visible steps (see .github/workflows/ci.yml).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

GOV = Path(__file__).resolve().parent
LEDGER = GOV.parent / "ledger"

CHECKS = [
    ("OPSEC forbidden-strings", [sys.executable, str(GOV / "check_forbidden_strings.py")]),
    ("ADR-ledger integrity", [sys.executable, str(GOV / "check_adr_ledger.py")]),
    ("claims drift-gate", [sys.executable, str(GOV / "audit_ledger.py"), "gate",
                           str(LEDGER / "evidence-pack.json")]),
    ("false-green meta-check", [sys.executable, str(GOV / "audit_ledger.py"), "meta-check"]),
]


def main() -> int:
    failed = []
    for name, cmd in CHECKS:
        print(f"\n=== {name} ===")
        rc = subprocess.run(cmd, cwd=GOV.parent).returncode
        if rc != 0:
            failed.append(name)
    print("\n" + "=" * 40)
    if failed:
        print("GOVERNANCE FAIL: " + ", ".join(failed))
        return 1
    print("GOVERNANCE OK: all invariants green.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
