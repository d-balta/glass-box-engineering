# OPSEC checklist

The operating model documented here was originally practised on a **private
codebase** that cannot be shown. This repo exists to make the *method* legible
while leaking **zero** of that private substrate. That is the paramount,
non-negotiable constraint — it overrides everything else, including making a point
look impressive.

This checklist is the human half of that discipline. The machine half is
`governance/check_forbidden_strings.py`, which fails the build if any denylisted
string appears anywhere in the repo. Run both before every publish.

## The rule

> Reimplement the mechanism at pattern level. Reference the private substrate
> **never**. When in doubt, leave it out.

## Categories that must never appear

The automated check enforces these; the checklist names them so a human can reason
about them too. (The check stores its denylist as **salted SHA-256 digests only** —
no plaintext and no reversible encoding — so the check file itself contains no
recoverable private string and is scanned like every other file. It detects a leak
by hashing candidate character-windows of each line and matching against the digest
set. Base64 would be *encoding*, not protection; a one-way hash is deliberate.)

- [ ] **Private product / project name** — the name of the private platform, in any
      casing or abbreviation, and any service-name prefix derived from it.
- [ ] **Tenant / customer / org names or slugs** — any identifier for a customer,
      tenant, ministry, or partner organisation.
- [ ] **Hostnames, domains, and IP addresses** — internal or edge hosts, private
      domains, tailnet or public IPs.
- [ ] **Internal filesystem paths** — absolute paths from the private repo or its
      hosts, home directories, mount points.
- [ ] **Collaborator / bot / account handles** — usernames, service-account names,
      agent-bot identities.
- [ ] **Figures from the private evidence pack** — any real count, percentage, or
      multiplier from the private project (service counts, speed-up multipliers,
      accuracy percentages, ADR/commit totals, "N+ microservices", "N+
      publications", venue or collaborator names). Every number in this repo is
      about *this repo itself* and is a floor.

## Pre-publish steps

1. [ ] `python3 governance/check_forbidden_strings.py` exits 0.
2. [ ] `python3 -m pytest governance/test_invariants.py` is green (includes the
       OPSEC test).
3. [ ] Manual skim of any new prose for paraphrased-but-identifiable references
       (a real figure reworded, a hostname turned into "our cluster in <city>").
4. [ ] Confirm every number in `ledger/` traces to a `repo.*` metric about this
       repo — no borrowed figures.
5. [ ] Confirm no screenshot, diagram, or embedded data carries private content.
6. [ ] `git log -p` on the range being published contains no denylisted string
       (history is public and permanent — no force-push to scrub it later).

## If a leak is found

- **Before publish:** fix it, re-run the check, and log the near-miss in
  `FAILURE-LOG.md` (a caught leak is a process success worth recording).
- **After publish:** treat as an incident. Because history is never rewritten,
  containment is about the private substrate's exposure, not about hiding the
  mistake — disclose, rotate anything sensitive, and record it.
