# Burkina Faso (`BFA`): what only this country needs

Read with [`SKILL.md`](../SKILL.md) from 3.1 on, for every DHIS2 instance of Burkina Faso. Each section
names the step it adds to.

## 3.1 The reference's config

Burkina Faso's live config has an older structure, and `check_config.py` rejects it
([ADR 0054](../../../../docs/decisions/0054-reference-config-adapted-when-rejected.md)). Start from the
reference config of its last verified candidate, in the private repo, as 3.1 item 3 says.

## 3.11 Known failures

- **The extract may fail because of the DHIS2 server.** At `v0.1.0` the BFA DHIS2 sent invalid JSON for
  the organisation units (`Expecting ',' delimiter`), and the old code failed the same way. It was
  checked and confirmed as a problem on the DHIS2 server, not in this repo's code, so there is nothing
  to fix here: expect it again. If it happens, the workaround: skip step 1 and share **one** existing
  `snt-dhis2-extracts` dataset into both workspaces. Check that its slug equals the extracts key in both
  configs and that neither workspace has a local copy of its own. Record that the extract went
  unverified.
- **`snt_dhs_indicators` fails in both**, at `snt_dhs_bednets_computation.ipynb`: the 2021 survey has 13
  ADM1 units and DHIS2 now has 17
  ([PIPE-14 · `snt_dhs_indicators`: stops when the survey predates a change of ADM1 units](../../../../docs/BACKLOG.md#pipe-14)).
  Record it as known, not as a finding, and go on: incidence then skips its N3 adjustment, in both.
