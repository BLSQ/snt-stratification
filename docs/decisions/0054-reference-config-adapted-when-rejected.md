# 0054. The reference workspace's config is adapted when the old code rejects the live one

Date: 2026-12-17
Status: Accepted (amends point 1 of [0052](0052-candidates-verified-against-reference-workspaces.md):
the config and the source of the pushed pipelines)

## Context

[ADR 0052](0052-candidates-verified-against-reference-workspaces.md) gives the reference workspace the
country's live `SNT_config.json`. In the first verification (Burkina Faso, `v1.0.0-rc.1`) that was not
possible: the live file has an older structure, and `validate_config()` of `snt_lib` `release-v1`, which
all 20 old pipelines run first, rejects it. Live workspaces often run older code than the head of
`snt_development`'s `main`, so other countries can be in the same case.

## Decision

1. **The live config is used as it is when the old code accepts it.**
2. **Otherwise it is adapted**: same country settings, DHIS2 IDs and dataset slugs, in the structure the
   old code requires. The differences from the live file are shown to the maintainer, who agrees to them,
   and noted in the country's report.
3. **The candidate uses the same content**, with the keys renamed by
   [ADR 0049](0049-dataset-key-is-the-uppercased-slug.md) and
   [ADR 0051](0051-pregnant-women-spelled-plural.md).
4. **Both files are checked before they are uploaded**, each with the `snt_lib` version its workspace's
   pipelines install, and kept with the live one in the country's record.
5. **The 20 old pipelines are pushed from a download** of `snt_development` at the recorded commit, not
   from a clone. The same download serves to explain differences.

The rest of ADR 0052 stands.

## Consequences

- Both workspaces still run on the same settings, so the comparison between them is as strong as before.
- The reference no longer shows what the live workspace would produce when its config was adapted. The
  report says so.

Source: verification of `v1.0.0-rc.1` in Burkina Faso, 2026-12-15 (Jira SNT25-746).
