# Niger (`NER`): what only this country needs

Read with [`SKILL.md`](../SKILL.md) from 3.1 on, for every DHIS2 instance of Niger. Each section names
the step it adds to.

## 3.3 Reference setup: the pyramid notebook

With `COUNTRY_CODE` `NER`, the old `snt_dhis2_extract` runs
`pipelines/snt_dhis2_extract/NER_transformations/NER_pyramid_format.ipynb` from the workspace's Files.
Neither the push nor `Pull scripts` puts it there, and a missing notebook is not an error: the old
extract logs `Notebook not found: …` as a warning and keeps the pyramid untransformed, so the pyramid and
every table after it differ from the candidate's.

The reference therefore runs **this candidate's** notebook, the one the candidate runs, not the old
repo's: the test is "old equals new", and the old repo's copy holds the coordinates this repo's has
redacted
([VAR-2 · Restore the redacted coordinates in the NER pyramid notebook](../../../../docs/BACKLOG.md#var-2)).
One line changes: its `CODE_PATH` points to `code/`, where the old code keeps the shared R, instead of
`shared/r/`. You make the copy, from this repo's root:
```bash
mkdir -p ignore/<tag>_verification/NER/<INSTANCE>/reference_files
sed "s|file.path(SNT_ROOT_PATH, 'shared', 'r') # shared R library (ADR 0038)|file.path(SNT_ROOT_PATH, 'code') # reference workspace: old code reads shared R from code/|" ~/snt-release-work/<tag>/snt-stratification-<tag>/pipelines/snt_dhis2_extract/code/NER_pyramid_format.ipynb > ignore/<tag>_verification/NER/<INSTANCE>/reference_files/NER_pyramid_format.ipynb
grep -c "file.path(SNT_ROOT_PATH, 'code')" ignore/<tag>_verification/NER/<INSTANCE>/reference_files/NER_pyramid_format.ipynb
```
**Expected:** `1`. If it prints `0`, the notebook's `CODE_PATH` line has changed: edit the copy by hand
so that `CODE_PATH` is `file.path(SNT_ROOT_PATH, 'code')`.

The maintainer uploads the copy to Files → `pipelines/snt_dhis2_extract/NER_transformations/` of the
reference, creating the folders that are missing. Wait for it with the size of your copy (`wc -c`)
("Waiting" in `SKILL.md`):
```bash
conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/wait_files.py pipelines/snt_dhis2_extract/NER_transformations NER_pyramid_format.ipynb:<bytes> --in <reference slug>
```
Note the size in the report's header and tick its row in the setup table.

In the reference's step 1 (3.11), `wait_runs.py` must not print the warning
`Notebook not found: …/NER_transformations/NER_pyramid_format.ipynb`. If it does, the run is not
comparable: have the file uploaded, then run step 1 again in both workspaces.

## 3.11 Known failures

Until [VAR-2 · Restore the redacted coordinates in the NER pyramid notebook](../../../../docs/BACKLOG.md#var-2)
and [VAR-3 · Re-base the NER incidence variant before Niger runs from this repo](../../../../docs/BACKLOG.md#var-3)
are done: the candidate's extract logs a `[WARNING]` from the pyramid hook (7 facilities without
coordinates), and its `snt_dhis2_incidence` is expected to fail at `snt_dhis2_incidence_NER.ipynb`.
Record both as known, not as findings, and go on: no later step reads the incidence output.
