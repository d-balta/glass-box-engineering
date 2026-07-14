"""Structural-invariant test suite for the glass-box witness repo.

These are the checks CI runs on every push. They are deliberately small and
readable — the point of a witness repo is that the gate is legible.

Run: `pytest governance/test_invariants.py -v`  (or `python3 -m pytest governance`)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GOV = REPO_ROOT / "governance"
LEDGER = REPO_ROOT / "ledger"
TAMPER = LEDGER / "tamper"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )


# --- (OPSEC) no private substrate ------------------------------------------
def test_opsec_no_forbidden_strings():
    r = run(str(GOV / "check_forbidden_strings.py"))
    assert r.returncode == 0, r.stdout + r.stderr


# --- ADR ledger integrity ---------------------------------------------------
def test_adr_ledger_wellformed_and_count_matches():
    r = run(str(GOV / "check_adr_ledger.py"))
    assert r.returncode == 0, r.stdout + r.stderr


# --- (a) drift-gate GREEN on the honest committed pack ----------------------
def test_gate_green_on_honest_pack():
    r = run(str(GOV / "audit_ledger.py"), "gate", str(LEDGER / "evidence-pack.json"))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "GATE GREEN" in r.stdout


# --- (b) false-green detector: meta-check reflects the gate result ----------
def test_meta_check_reflects_gate_result(tmp_path):
    # OK after a GREEN gate: reality was consumed and the gate passed.
    ok_receipt = tmp_path / "ok.json"
    run(str(GOV / "audit_ledger.py"), "gate", str(LEDGER / "evidence-pack.json"),
        "--receipt", str(ok_receipt))
    r = run(str(GOV / "audit_ledger.py"), "meta-check", "--receipt", str(ok_receipt))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "META-OK" in r.stdout

    # RED after a RED gate: a green meta-check must not sit on a red gate run.
    # The gate on a tamper fixture writes exit=1; meta-check must propagate it.
    red_receipt = tmp_path / "red.json"
    run(str(GOV / "audit_ledger.py"), "gate", str(TAMPER / "tamper-edited-value.json"),
        "--receipt", str(red_receipt))
    r2 = run(str(GOV / "audit_ledger.py"), "meta-check", "--receipt", str(red_receipt))
    assert r2.returncode == 1, r2.stdout + r2.stderr
    assert "META-FAIL" in r2.stdout


# --- (a/c/d) every tamper fixture must turn the gate RED --------------------
TAMPERS = {
    "tamper-edited-value.json": "value drift",
    "tamper-forged-sha.json": "head_sha",
    "tamper-leaked-gated.json": "gated_out set differs",
    "tamper-stripped-context.json": "operator degeneracy",
}


@pytest.mark.parametrize("fixture,expected", TAMPERS.items())
def test_tamper_fixture_goes_red(fixture, expected, tmp_path):
    receipt = tmp_path / "receipt.json"
    r = run(str(GOV / "audit_ledger.py"), "gate", str(TAMPER / fixture),
            "--receipt", str(receipt))
    assert r.returncode == 1, f"expected RED for {fixture}\n{r.stdout}{r.stderr}"
    assert expected in r.stdout, f"{fixture}: missing '{expected}'\n{r.stdout}"


# --- structural-check-count metric matches reality --------------------------
def test_structural_check_count_metric_is_honest():
    """The published `repo.structural_check_count` must equal the number of test
    functions in this file — the figure cannot silently over-state coverage."""
    snapshot = json.loads(
        sorted(LEDGER.glob("metrics-*.json"))[-1].read_text(encoding="utf-8"))
    declared = snapshot["metrics"]["repo.structural_check_count"]
    source = Path(__file__).read_text(encoding="utf-8")
    # count top-level test_ functions (parametrized counts once)
    actual = sum(1 for line in source.splitlines() if line.startswith("def test_"))
    assert declared == actual, (
        f"ledger says {declared} structural checks but this file defines {actual}")
