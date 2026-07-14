#!/usr/bin/env python3
"""OPSEC structural invariant: the repository must contain ZERO strings derived
from the private platform this method was learned on.

Why this exists
---------------
`glass-box-engineering` is a *witness* repo. It documents an operating model
(one operator directing an agent fleet under governance) that was practised on a
private codebase. The paramount, non-negotiable rule for publishing it is:
**reimplement the mechanism at pattern level; leak none of the private
substrate** — no product name, tenant/customer slugs, hostnames, internal
paths, collaborator handles, or any figure from the private evidence pack.

This check is the machine that enforces that rule on every commit and in CI.

Design note — hashes, not literals (and not base64)
---------------------------------------------------
The denylist is stored as **salted SHA-256 digests only**. There is no plaintext
and no reversible encoding (base64 is *encoding*, not protection — it decodes in
one line). A digest is one-way: this file, though public, contains no recoverable
private string. To detect a leak we hash candidate character-windows of each
scanned line (one window per known token length) and test membership against the
digest set — so the check enforces identically to a substring match without ever
holding the tokens.

Because the file holds no recoverable substrate, it is **not** excluded from its
own scan: the enforcement file is audited like every other file. (A brute-force
of a low-entropy token against the published salt is theoretically possible; the
salt only removes the decode-ready manifest, and the human half of the discipline
in `OPSEC-CHECKLIST.md` remains load-bearing.)

Exit codes
----------
0  clean
1  one or more forbidden strings found (prints file:line for each)
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

# Fixed, public salt. It does not make the digests secret; it removes any
# cross-reference / rainbow-table shortcut and documents the hashing scheme
# version. Rotating the salt requires regenerating _FORBIDDEN_HASHES.
_SALT = "glass-box-engineering::opsec::v1"

# Salted SHA-256 (hex) of each forbidden token. Categories (not order-aligned):
# private product name; tenant/customer/org slugs; hostnames + IPs; internal
# filesystem paths; collaborator/bot handles; figures from the private evidence
# pack. Regenerate with tools/regen (kept out of the repo) if the source list
# changes; the plaintext list is never committed.
_FORBIDDEN_HASHES = frozenset({
    "1402930848038babdbf9e8d5b371614e9bce6cab953a3704482117358e4755f0",
    "19ebdeb7fccb3bb4f7af7fe4d994107ee446fb79cf99d06ac827077a90b85251",
    "210b78942304a394fe5952dc25d7de867ba60dd48dbeed8fe93fe47985cf7d6b",
    "27668b203318a6d40d58526af02ec1969f599533c0608c4d5a0fbfc2a86f547b",
    "27c0b1128bba848bf57785367e331b84c1fe6f125010a0b2fa9b1d2cdd59f99b",
    "30e0f7fc30728c86a8508189622c1a4d5bc0563c8d840bcc4d4ff37843f0cd10",
    "3f1d5e2e695d0f06c3427cc6f25379c43ec142733e758130c78d14dbfc847850",
    "5346e0b04a4009fdf7aad5a37ac6d85ac1e0fa801a7e39fa40c2c8eae11553a9",
    "53a67fc3b10d486c72dd7ab579df9cb5dd5e6d1ba70122bdc353fc850fe12f0b",
    "7f1f4225b33fbaa3e0ffc91fa2ffb26e970779b08d75a8fb90bd0e42f2618bfc",
    "891158834df7eb0dc4da8694f88c253f57385ea5bf28c8f77bd14c0caeca78c9",
    "91989be10fa474fcdd748f75a8985e711d23a83fdcd26a3d3e57559cee017873",
    "935344e3930f48f63bb20d6cf2e1f21408b2db138ea3119459642f9348edeaeb",
    "956de7b729f48c2299f04e7b724c8e343efcda8555975ebff0250d92af4631f6",
    "ad60acd28eb6a27fb50b4f153ffc3e0e7f8de22115489131675b993fabc5c566",
    "b6fb178821bf51da401fa1b31231e05b73b1ff66d71b4583028d6bfa8732dec1",
    "c79485622f49e1e62d7e185290211482e29844bffbd3c1235c971a4c23afddb1",
    "ca9d0e9ec17de61896062daeb169ca9d31e0de42fc6195636624cbd7729b2565",
    "d1587bf829d676ba6dd3fac86a5c15ecb65854389f865dcdb001168119b80bd2",
    "d8d989025c06097700a8c901cdcc7ad98008d419d9883fcbe09dcccb152484fe",
    "dd557df284f041185c6895473cd3b7d1f79a4cceacb92c47a12ae821a088ccec",
    "e670c6c83d8fac62657add566606c8d02df65d52df8c3ab71d5be0e9a6850a25",
    "e6ed1fcc8519aa1884cf459b9f6f00cc9a62983c6d50647db68f1dfbb9dafb72",
    "ed21d55a00db4db49462417633970877934ebf9bc124554f3d303df25a3f9e4a",
    "f203ade5b04bea8ba412368f5b94c5c92f78d2b5a7d60cfbd7847be9aff86a65",
    "f87b87f0467d48b1c9d12c77d002ed943af1eb27981b2e340e44a0c9ea6b3ef2",
    "fb179509f64eace457fd7f7fe24b61a122609d028accfe9e7f8c2f23e329b70e",
    "fcd0b8edfc537e6a8483425c33c751069a1184b55a5279171aea92e49e159b6a",
    "fd8fd09853bd7cd7f02d2e2fcfcf482a49bb598e212a4a7721a51397299a37d3",
})

# The distinct character-lengths of the forbidden tokens. Publishing the set of
# lengths leaks nothing meaningful and lets the scanner slide exactly the right
# windows (a substring match is reproduced without holding the substrings).
_WINDOW_LENGTHS = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17, 23)

TEXT_SUFFIXES = {
    ".py", ".md", ".txt", ".json", ".yml", ".yaml", ".toml", ".cfg",
    ".ini", ".sh", ".example", "",
}
SKIP_DIRS = {".git", "__pycache__", ".mypy_cache", ".pytest_cache", "generated"}


def _hash(s: str) -> str:
    return hashlib.sha256((_SALT + s).encode("utf-8")).hexdigest()


def _line_has_forbidden(line: str) -> bool:
    n = len(line)
    for length in _WINDOW_LENGTHS:
        if length > n:
            continue
        for i in range(n - length + 1):
            if _hash(line[i:i + length]) in _FORBIDDEN_HASHES:
                return True
    return False


def iter_text_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            if p.suffix.lower() in TEXT_SUFFIXES:
                yield p


def scan(root: Path) -> list[tuple[Path, int]]:
    hits: list[tuple[Path, int]] = []
    for path in iter_text_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if _line_has_forbidden(line):
                hits.append((path, lineno))
    return hits


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1]
    hits = scan(root)
    if hits:
        print("OPSEC FAIL: forbidden platform-derived strings found:")
        for path, lineno in hits:
            rel = path.relative_to(root)
            print(f"  {rel}:{lineno}  matched a denylisted token (by salted hash)")
        print(f"\n{len(hits)} leak(s). This repo must contain zero private substrate.")
        return 1
    print(f"OPSEC OK: scanned under {root} — no forbidden strings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
