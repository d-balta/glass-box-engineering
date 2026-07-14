#!/usr/bin/env python3
"""Dogfooded claims-ledger auditor for this witness repo.

This is a small, self-contained reimplementation (pattern level) of the four
mechanisms documented at https://github.com/d-balta/claims-auditor . It exists
here so `glass-box-engineering` can run the auditor gate on *its own* ledger in
CI — the repo eats its own dog food. The standalone `claims-auditor` tool is the
fuller, better-tested version; this file is deliberately minimal and generic.

The four mechanisms
-------------------
(a) drift-gate          — the committed evidence pack must match a pack faithfully
                          re-derived from its pinned snapshot. Any divergence in
                          head_sha, gated-out set, claim-id set, or a value beyond
                          tolerance is RED (fabricated / tampered provenance).
(b) false-green detector— every gate run writes generated/gate-receipt.json;
                          `meta-check` asserts reality was actually consumed
                          (claims_verified >= 1, snapshot exists non-empty, etc.)
                          and distinguishes a tooling-crash RED from a
                          validator-diagnostic RED.
(c) operator-degeneracy — a single-operator (or DROP-HERE / DEFER-delivery) metric
                          surfaced as a public health claim is RED.
(d) fail-closed render   — every figure is substituted from the snapshot (no naked
                          numbers); an unresolved token or a missing metric_key
                          fails closed; public_safe:false claims are withheld into
                          gated_out and emitted only with --include-gated + --gate.

Usage
-----
  audit_ledger.py render  [--ledger-dir DIR] [--include-gated --gate NAME]
  audit_ledger.py gate    <pack.json> [--ledger-dir DIR] [--tolerance 0.5]
                          [--strict-freshness] [--receipt PATH]
  audit_ledger.py meta-check [--receipt PATH] [--ledger-dir DIR]

Exit codes: 0 GREEN, 1 RED. A GREEN gate line doubles as an execution receipt.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LEDGER = REPO_ROOT / "ledger"
DEFAULT_RECEIPT = REPO_ROOT / "generated" / "gate-receipt.json"

_TOKEN_RE = re.compile(r"\{[^}]*\}")


class GateError(Exception):
    """A validator diagnostic (a real, intended RED)."""


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _snapshot_path(ledger_dir: Path, date: str) -> Path:
    return ledger_dir / f"metrics-{date}.json"


def _all_snapshot_dates(ledger_dir: Path) -> list[str]:
    dates = []
    for p in ledger_dir.glob("metrics-*.json"):
        m = re.match(r"metrics-(\d{4}-\d{2}-\d{2})\.json$", p.name)
        if m:
            dates.append(m.group(1))
    return sorted(dates)


# ---------------------------------------------------------------------------
# (d) fail-closed renderer
# ---------------------------------------------------------------------------
def render_pack(ledger_dir: Path, date: str, include_gated: bool = False,
                gate_name: str | None = None) -> dict:
    snap_path = _snapshot_path(ledger_dir, date)
    if not snap_path.exists():
        raise GateError(f"cited snapshot does not exist: {snap_path.name} "
                        f"(fabricated provenance)")
    snapshot = _load(snap_path)
    metrics = snapshot.get("metrics", {})
    head_sha = snapshot.get("head_sha", "")
    catalog = _load(ledger_dir / "catalog.json")["metrics"]
    claims_map = _load(ledger_dir / "claims-map.json")["claims"]

    if include_gated and not gate_name:
        raise GateError("--include-gated requires a named --gate")

    claims: list[dict] = []
    gated_out: list[str] = []
    for cm in claims_map:
        cid = cm["id"]
        key = cm["metric_key"]
        if key not in metrics:
            # unverifiable: absent metric_key fails closed
            raise GateError(f"claim {cid} references metric '{key}' absent from "
                            f"snapshot {date} — unverifiable, fail closed")
        value = metrics[key]
        cat = catalog.get(key, {})
        verdict = cat.get("applicability", {}).get("verdict", "UNKNOWN")

        try:
            text = cm["framing"].format(value=value)
        except (KeyError, IndexError, ValueError) as e:
            # An unknown/invalid framing token (e.g. "{foo}") must fail CLOSED as a
            # validator diagnostic, not crash the tool with a raw traceback.
            raise GateError(f"claim {cid} framing has an unknown or invalid template "
                            f"token ({e!r}) — refusing (fail closed, not crash)")
        if _TOKEN_RE.search(text):
            raise GateError(f"claim {cid} has unresolved template token after "
                            f"render: {text!r} — refusing (no placeholders)")

        entry = {
            "id": cid,
            "metric_key": key,
            "kind": cm.get("kind", "count"),
            "value": value,
            "as_of": date,
            "head_sha": head_sha,
            "tier": "public",
            "verdict": verdict,
            "caveat": "n=1 micro-scale seed",
            "context_only": bool(cm.get("context_only", False)),
            "text": text,
        }

        if not cm.get("public_safe", False):
            if include_gated:
                entry["tier"] = f"gated:{gate_name}"
                claims.append(entry)
            else:
                gated_out.append(cid)
        else:
            claims.append(entry)

    claims.sort(key=lambda c: c["id"])
    gated_out.sort()
    return {
        "source": {"snapshot_date": date, "head_sha": head_sha},
        "tier_default": "public",
        "gated_out": gated_out,
        "claims": claims,
    }


# ---------------------------------------------------------------------------
# (c) operator-degeneracy / author-coupled check
# ---------------------------------------------------------------------------
def check_operator_degeneracy(pack: dict, catalog: dict) -> list[str]:
    reds: list[str] = []
    for c in pack.get("claims", []):
        cat = catalog.get(c["metric_key"], {})
        verdict = cat.get("applicability", {}).get("verdict", "")
        condition = cat.get("applicability", {}).get("condition", "")
        dimension = cat.get("dimension", "")
        surfaced = not str(c.get("tier", "")).startswith("gated:")
        if not surfaced:
            continue
        if condition == "single_operator" and not c.get("context_only", False):
            reds.append(f"claim {c['id']} is a single_operator metric surfaced "
                        f"as health WITHOUT context_only:true (operator degeneracy)")
        if verdict == "DROP-HERE":
            reds.append(f"claim {c['id']} surfaces a DROP-HERE metric "
                        f"({c['metric_key']}) not meaningful at this scale")
        if verdict == "DEFER" and dimension == "delivery":
            reds.append(f"claim {c['id']} surfaces a DEFER delivery-dimension "
                        f"metric ({c['metric_key']}) as health")
    return reds


# ---------------------------------------------------------------------------
# (a) drift-gate
# ---------------------------------------------------------------------------
def gate(pack_path: Path, ledger_dir: Path, tolerance: float,
         strict_freshness: bool) -> tuple[int, list[str], int]:
    reasons: list[str] = []
    committed = _load(pack_path)
    src = committed.get("source", {})
    date = src.get("snapshot_date")
    if not date:
        raise GateError("committed pack has no source.snapshot_date")

    # provenance existence
    if not _snapshot_path(ledger_dir, date).exists():
        raise GateError(f"cited snapshot metrics-{date}.json does not exist in "
                        f"source — fabricated provenance (RED)")

    faithful = render_pack(ledger_dir, date)
    catalog = _load(ledger_dir / "catalog.json")["metrics"]

    # head_sha
    if src.get("head_sha") != faithful["source"]["head_sha"]:
        reasons.append("head_sha in committed pack does not match the snapshot's "
                       "head_sha (forged / stale provenance)")

    # gated-out set
    if set(committed.get("gated_out", [])) != set(faithful["gated_out"]):
        reasons.append(
            "gated_out set differs from faithful render "
            f"(committed={sorted(committed.get('gated_out', []))} "
            f"faithful={faithful['gated_out']}) — a withheld claim may have leaked")

    # claim-id set
    committed_ids = {c["id"] for c in committed.get("claims", [])}
    faithful_ids = {c["id"] for c in faithful["claims"]}
    if committed_ids != faithful_ids:
        reasons.append(f"claim-id set differs (committed={sorted(committed_ids)} "
                       f"faithful={sorted(faithful_ids)})")

    # per-claim value drift
    faithful_by_id = {c["id"]: c for c in faithful["claims"]}
    verified = 0
    for c in committed.get("claims", []):
        fid = faithful_by_id.get(c["id"])
        if fid is None:
            continue
        cv, fv = c.get("value"), fid.get("value")
        if isinstance(cv, (int, float)) and isinstance(fv, (int, float)):
            if abs(float(cv) - float(fv)) > tolerance:
                reasons.append(f"claim {c['id']} value drift: committed={cv} "
                               f"faithful={fv} (> tolerance {tolerance})")
            else:
                verified += 1
        elif cv != fv:
            reasons.append(f"claim {c['id']} value differs: {cv!r} != {fv!r}")
        # fail-closed: the committed text must EXACTLY equal the faithfully
        # re-rendered text. A substring test on the value would pass an inflated
        # super-string (value 3 sits inside "300 ...", 6 inside "60 ..."); exact
        # equality against the faithful render closes that hole.
        if str(c.get("text", "")) != str(fid.get("text", "")):
            reasons.append(f"claim {c['id']} text does not match the faithful "
                           f"render (committed={c.get('text')!r} "
                           f"faithful={fid.get('text')!r}) — naked/placeholder/"
                           f"tampered text is forbidden")

    # (c) operator-degeneracy on the committed pack
    reasons.extend(check_operator_degeneracy(committed, catalog))

    # staleness: a newer snapshot exists than the one pinned
    newer = [d for d in _all_snapshot_dates(ledger_dir) if d > date]
    if newer:
        msg = (f"pinned snapshot {date} is stale; newer snapshot(s) exist: "
               f"{newer}")
        if strict_freshness:
            reasons.append(msg + " (--strict-freshness)")
        else:
            reasons.append("WARN: " + msg)

    hard = [r for r in reasons if not r.startswith("WARN:")]
    exit_code = 1 if hard else 0
    return exit_code, reasons, verified


# ---------------------------------------------------------------------------
# receipts + (b) false-green detector
# ---------------------------------------------------------------------------
def write_receipt(receipt_path: Path, *, date: str, head_sha: str,
                  claims_verified: int, exit_code: int) -> None:
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "claims_verified": claims_verified,
        "snapshot_date": date,
        "head_sha": head_sha,
        "exit": exit_code,
        "ran_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def meta_check(receipt_path: Path, ledger_dir: Path) -> int:
    """(b) Assert the gate actually consumed reality. Impossible to go green
    without proof that committed-vs-regenerated reality was compared."""
    if not receipt_path.exists():
        print("META-FAIL: no gate receipt — the gate never ran (or crashed "
              "before writing). Treating as tooling-crash RED (validated nothing).")
        return 1
    try:
        receipt = _load(receipt_path)
    except json.JSONDecodeError as e:
        print(f"META-FAIL: gate receipt is not valid JSON ({e}) — tooling-crash RED.")
        return 1

    problems = []

    # A green meta-check must never sit on top of a RED gate run. The receipt
    # records the gate's own exit; propagate it, distinguishing a tooling-crash
    # RED (nothing was verified) from a validator-diagnostic RED (a real tamper
    # was caught). Mirrors the standalone false-green detector.
    gate_exit = receipt.get("exit")
    if gate_exit not in (0, None):
        cv_val = receipt.get("claims_verified", 0)
        kind = ("tooling-crash (nothing verified)"
                if not isinstance(cv_val, int) or cv_val < 1
                else "validator-diagnostic (a tamper was caught)")
        problems.append(f"gate receipt records a RED run (exit={gate_exit}, "
                        f"{kind}) — meta-check cannot be green over a red gate")

    ran_at = receipt.get("ran_at")
    try:
        age = _dt.datetime.now(_dt.timezone.utc) - _dt.datetime.fromisoformat(ran_at)
        if age > _dt.timedelta(hours=24):
            problems.append(f"receipt is stale (ran {age} ago) — reality not fresh")
    except (TypeError, ValueError):
        problems.append("receipt has no parseable ran_at timestamp")

    cv = receipt.get("claims_verified", 0)
    if not isinstance(cv, int) or cv < 1:
        problems.append(f"claims_verified={cv} (< 1) — zero claims compared is a "
                        f"FALSE GREEN (mirrors the rc=5 / 0-collected rule)")

    date = receipt.get("snapshot_date")
    snap = _snapshot_path(ledger_dir, date) if date else None
    if not snap or not snap.exists() or snap.stat().st_size == 0:
        problems.append(f"named snapshot for {date} is missing or empty")
    else:
        try:
            faithful = render_pack(ledger_dir, date)
            if not faithful.get("claims"):
                problems.append("faithful pack rendered empty — nothing to compare")
        except GateError as e:
            problems.append(f"faithful re-render failed: {e}")

    if problems:
        print("META-FAIL: false-green detector tripped:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"META-OK: gate consumed reality (claims_verified={cv}, "
          f"snapshot={date}, exit={receipt.get('exit')}).")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Dogfooded claims-ledger auditor.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render")
    r.add_argument("--ledger-dir", type=Path, default=DEFAULT_LEDGER)
    r.add_argument("--date", default=None)
    r.add_argument("--include-gated", action="store_true")
    r.add_argument("--gate", default=None)

    g = sub.add_parser("gate")
    g.add_argument("pack", type=Path)
    g.add_argument("--ledger-dir", type=Path, default=DEFAULT_LEDGER)
    g.add_argument("--tolerance", type=float, default=0.5)
    g.add_argument("--strict-freshness", action="store_true")
    g.add_argument("--receipt", type=Path, default=DEFAULT_RECEIPT)

    m = sub.add_parser("meta-check")
    m.add_argument("--receipt", type=Path, default=DEFAULT_RECEIPT)
    m.add_argument("--ledger-dir", type=Path, default=DEFAULT_LEDGER)

    args = ap.parse_args(argv[1:])

    if args.cmd == "render":
        date = args.date or _all_snapshot_dates(args.ledger_dir)[-1]
        try:
            pack = render_pack(args.ledger_dir, date, args.include_gated, args.gate)
        except GateError as e:
            print(f"RENDER-FAIL: {e}")
            return 1
        print(json.dumps(pack, indent=2))
        return 0

    if args.cmd == "gate":
        try:
            exit_code, reasons, verified = gate(
                args.pack, args.ledger_dir, args.tolerance, args.strict_freshness)
        except GateError as e:
            # validator diagnostic — a real RED, still write a receipt so
            # meta-check can see the gate ran and produced exit 1.
            print(f"GATE RED (validator diagnostic): {e}")
            write_receipt(args.receipt, date="unknown", head_sha="unknown",
                          claims_verified=0, exit_code=1)
            return 1
        committed = _load(args.pack)
        date = committed.get("source", {}).get("snapshot_date", "unknown")
        head_sha = committed.get("source", {}).get("head_sha", "unknown")
        write_receipt(args.receipt, date=date, head_sha=head_sha,
                      claims_verified=verified, exit_code=exit_code)
        for reason in reasons:
            print(("WARN " if reason.startswith("WARN:") else "RED  ") +
                  reason.removeprefix("WARN: "))
        if exit_code == 0:
            print(f"GATE GREEN: {args.pack.name} matches faithful render of "
                  f"snapshot {date}; {verified} claim(s) verified against reality.")
        else:
            print(f"GATE RED: {args.pack.name} diverges from faithful reality.")
        return exit_code

    if args.cmd == "meta-check":
        return meta_check(args.receipt, args.ledger_dir)

    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
