# ADR-000: Why this repository exists

**Status:** Accepted (2026-07-14)
**Deciders:** the operator (single-operator project — see the honesty note below)
**Supersedes:** none

## Context

I spent a long stretch working in a way that is easy to describe badly and hard
to describe honestly: **one person directing a fleet of AI coding agents**, under
a governance discipline strict enough that the output could be trusted. The
discipline mattered more than the agents. Decisions were written down before code
(architecture decision records). Invariants were encoded as tests that fail the
build, not as prose nobody reads. Claims about the work were tied to regenerable
evidence, not vibes. Failures were logged, in public, uncurated.

That work happened on a **private codebase** I cannot show. So the method is
invisible — which is the worst outcome, because the method is the transferable
part. Anyone can rent the same models. Almost nobody runs them under a governance
loop that makes the results legible and honest.

This repository is my attempt to make the **operating model** legible **without
leaking a single byte of the private substrate**. It is a "glass box": you can
see the machine, not the customer's data inside it.

## Decision

Create `glass-box-engineering` as a **witness repository**. It does three things:

1. **Documents the operating model** as a runbook
   (`docs/operating-model.md`): issue → ADR → agent dispatch → structural test →
   evidence gate → reviewed merge, plus the operator's judgment calls (what to
   intervene on, what to refuse to merge, and why).
2. **Records its own decisions as ADRs from commit one** — this file is ADR-000,
   proving the discipline it describes by practising it on itself.
3. **Dogfoods a real governance tool** (`claims-auditor`, see ADR-002) by running
   that tool's gate on this repo's own claims ledger in CI — with the aim of
   growing a visible, honest red-then-green history in the Actions tab instead of a
   marketing page. (That commit-history red→green is the planned first forward
   action — not yet in history as of the 2026-07-14 seed; see `SESSION-LOG.md`.
   What exists at seed is a within-run gate RED via the CI negative control and the
   tamper fixtures.)

The repository is **reimplemented at pattern level**. Every mechanism here was
rebuilt from scratch as generic code. No private names, hostnames, paths,
handles, or figures appear anywhere; an automated OPSEC check
(`governance/check_forbidden_strings.py`) fails the build if they do.

## Consequences

**What this proves.** That the operating model is real and self-consistent: the
repo governs itself by the rules it documents, and the gates genuinely go red
when tampered with (see the tamper fixtures under `ledger/tamper/`).

**What this does NOT prove.** This is **n = 1, micro-scale, and seeded on
2026-07-14** — the day this file was written. It is not a platform, not a
multi-week public track record, and not evidence that the method scales. The
honest scope is stated plainly in `README.md`. Any figure in this repo is a
floor and is about *this repo itself* (e.g. "3 ADRs"), never a private-project
number.

**Honesty note on "Deciders".** A single operator wrote and accepted this ADR.
That is disclosed rather than dressed up as a committee. The claims ledger
encodes `operator_count = 1` as a **context-only** metric precisely so it can
never be surfaced as a team-scale signal — the auditor fails the build if anyone
tries (mechanism c, ADR-002).

**No force-push.** History here is the product. Mistakes stay in the log. See
`FAILURE-LOG.md` and `SESSION-LOG.md`.
