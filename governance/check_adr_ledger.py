#!/usr/bin/env python3
"""Structural invariant: decisions are recorded as ADRs *before* code, and the
ledger's ADR count matches reality.

Enforces:
  1. Every docs/adr/ADR-NNN-*.md has the required sections
     (Status / Context / Decision / Consequences) and a Status line.
  2. The number of ADR files equals ledger snapshot metric `repo.adr_count`
     (so the published figure can never drift from the filesystem truth).

Exit 0 clean, 1 on any violation.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ADR_DIR = REPO_ROOT / "docs" / "adr"
REQUIRED_SECTIONS = ("## Context", "## Decision", "## Consequences")
ADR_RE = re.compile(r"^ADR-\d{3}-.*\.md$")


def latest_snapshot(ledger_dir: Path) -> Path:
    snaps = sorted(ledger_dir.glob("metrics-*.json"))
    if not snaps:
        raise SystemExit("no snapshot found under ledger/")
    return snaps[-1]


def main() -> int:
    problems: list[str] = []
    adr_files = sorted(p for p in ADR_DIR.glob("ADR-*.md") if ADR_RE.match(p.name))
    if not adr_files:
        print("ADR-LEDGER FAIL: no ADR files found — decisions must be recorded.")
        return 1

    for adr in adr_files:
        text = adr.read_text(encoding="utf-8")
        for section in REQUIRED_SECTIONS:
            if section not in text:
                problems.append(f"{adr.name}: missing section '{section}'")
        if not re.search(r"^\*\*Status:\*\*|^- \*\*Status:\*\*|^## Status",
                         text, re.MULTILINE):
            problems.append(f"{adr.name}: no Status line")

    snapshot = json.loads(latest_snapshot(REPO_ROOT / "ledger").read_text())
    declared = snapshot.get("metrics", {}).get("repo.adr_count")
    actual = len(adr_files)
    if declared != actual:
        problems.append(
            f"ledger repo.adr_count={declared} but {actual} ADR files exist — "
            f"published figure has drifted from filesystem truth")

    if problems:
        print("ADR-LEDGER FAIL:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"ADR-LEDGER OK: {actual} ADRs, all well-formed, ledger count matches.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
