# 0053. Verification records are copied to a private repo

Date: 2026-12-16
Status: Accepted (amends point 4 of [0052](0052-candidates-verified-against-reference-workspaces.md):
where the report is kept)

## Context

The tests run on a release candidate decide whether it is promoted, and what its release notes may say
was verified. [ADR 0052](0052-candidates-verified-against-reference-workspaces.md) keeps each country's
report in the git-ignored `ignore/` folder, so it exists on one person's computer only. Nobody else can
see what was tested, when and how, or what to follow up when an issue surfaces later.

This repo is public, so the reports do not belong in it.

## Decision

1. **A private repo, `BLSQ/snt-release-verification`, holds a copy of each record**: the report, the
   checker's report, the configs and the summaries of each country and DHIS2 instance, and one
   `decision.md` per candidate, failed candidates included.
2. **Testing still writes to `ignore/<tag>_verification/` first**, in one folder per country and
   instance (`BFA/REDOP/`). The `release` skill copies it to a clone of the private repo only after an
   explicit yes, and the maintainer commits and pushes.
3. **Only `.md` and `.json` files are copied**, never country data or credentials. The copy never
   deletes anything, and one push covers one country and instance.
4. **No promotion without its record.** Before the full release is created, `decision.md` and the
   report of every verified country must be in the private repo.
5. Closed records are not rewritten: later findings are added as dated notes. Follow-up work stays in
   [`BACKLOG.md`](../BACKLOG.md).

The rest of ADR 0052 stands, including the rest of its point 4: the checklist report, the release-notes
row per country, and "verified on real data", never "guaranteed".

## Consequences

- The evidence behind a release outlives one computer, and colleagues with access can read it.
- Until someone says yes to the push, the record is still on one computer only. The skill reminds them
  during testing.
- The file filter cannot tell whether a `.json` holds a token or data values, so the skill scans and
  checks the files before each copy.
- Run logs and HTML reports stay in OpenHEXA, so both workspaces of a country are kept at least until
  the next full release.
- Rejected: writing directly in the clone (it needs commits during testing), GitHub issues or
  Confluence (they separate the evidence from the report), and release attachments (public).

Source: discussion 2026-12-15 to 2026-12-16 (Jira SNT25-746).
