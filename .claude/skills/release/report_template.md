# Verification report: `<tag>`, `<CC>`

Template for the `release` skill, step 3.1. The agent copies it to
`ignore/<tag>_verification/<CC>/<INSTANCE>/report.md` and fills it in from the runs it reads and from
what the maintainer reports in the chat. It stays in `ignore/` and is never committed to
snt-stratification; it is copied to `BLSQ/snt-release-verification` when the maintainer says yes. Write
only paths, counts, run IDs and hashes here: no data values, no tokens, no URLs with credentials.

Ticks: ✅ done and as expected · ❌ failed or unexpected (say why) · ⏭ skipped (say why) · ⬜ not yet.

## Header

| Field | Value |
|---|---|
| Candidate | `<tag>`, commit `<sha>` |
| Started / finished | |
| Jira ticket | (where follow-up work goes) |
| Country | `<CC>` |
| DHIS2 instance | (SNIS, HMIS, NMDR, …) |
| DHIS2 connection name | (the same in both workspaces) |
| Data period | (Period start, Period end of the extract) |
| Candidate workspace | `snt-v100-rc1-<cc>-test` |
| Reference workspace | `snt-v100-ref-<cc>` |
| Reference code | `snt_development@<sha>` |
| Candidate config | `SNT_CONFIGURATION`, version |
| Reference config | Files → `configuration/SNT_config.json`, uploaded on … (size). Also uploaded: `configuration/SNT_metadata.json` (size); the country files of `countries/<CC>.md`, if any (size) |
| Pipelines not run here | (each with the maintainer's reason, the later steps it blocks, and the country that will test them) |

**The agent runs pipelines only in the two workspaces above.**

## 1. Setup

| Item | Candidate | Reference |
|---|---|---|
| Image `blsq/openhexa-blsq-r-environment:latest` | ⬜ | ⬜ |
| DHIS2 connection | ⬜ | ⬜ |
| Climate data store connection | ⬜ | ⬜ |
| Config uploaded (candidate: new keys; reference: old keys) | ⬜ | ⬜ |
| `openhexa-deploy` connection | ⬜ | n/a |
| Pipelines installed (candidate: the deployer; reference: 20 pushes) | ⬜ | ⬜ |
| `configuration/SNT_metadata.json` | n/a | ⬜ |
| Country files of `countries/<CC>.md`, if any | n/a | ⬜ |
| DHS survey zips in `data/dhs/raw/` (only where DHS data exists; before step 16) | ⬜ | ⬜ |
| User population file (only if the country has one) | ⬜ | ⬜ |

## 2. Deployer and checker (candidate only)

| Step | Result | Run ID | Notes |
|---|---|---|---|
| 3.4 Deployer pushed by hand | ⬜ | n/a | |
| 3.5 Deployer, dry run | ⬜ | | |
| 3.6 Deployer, for real | ⬜ | | |
| 3.7 Same tag again (one country is enough) | ⬜ | | |
| 3.8 Checker, verification mode | ⬜ | | |
| 3.9 Checker, attribution mode (one country is enough) | ⬜ | | |
| 3.10 Single-pipeline deployer, dry run (one country is enough) | ⬜ | | |

## 3. Pipelines

Parameters: the same in both workspaces, except `Pull scripts` ON in the reference and
`Use custom notebooks` OFF in the candidate. Compared = the last line of `wait_runs.py`.

| # | Pipeline | Parameters | Reference run | Candidate run | Compared | Notes |
|---|---|---|---|---|---|---|
| 1 | `snt_dhis2_extract` | | ⬜ | ⬜ | ⬜ | |
| 2 | `snt_dhis2_formatting` | | ⬜ | ⬜ | ⬜ | |
| 3 | `snt_user_population` | | ⬜ | ⬜ | ⬜ | |
| 4 | `snt_dhis2_population_transformation` | | ⬜ | ⬜ | ⬜ | |
| 5 | `snt_dhis2_outliers_imputation_iqr` | | ⬜ | ⬜ | ⬜ | |
| 6 | `snt_dhis2_outliers_imputation_median` | | ⬜ | ⬜ | ⬜ | |
| 7 | `snt_dhis2_outliers_imputation_path` | | ⬜ | ⬜ | ⬜ | |
| 8 | `snt_dhis2_outliers_imputation_magic_glasses` | | ⬜ | ⬜ | ⬜ | |
| 9 | `snt_dhis2_outliers_imputation_mean` | | ⬜ | ⬜ | ⬜ | |
| 10 | `snt_dhis2_reporting_rate_dataset` | | ⬜ | ⬜ | ⬜ | |
| 11 | `snt_dhis2_reporting_rate_dataelement` | | ⬜ | ⬜ | ⬜ | |
| 12 | `snt_era5_climate_data` | | ⬜ | ⬜ | ⬜ | |
| 13 | `snt_worldpop_extract` | | ⬜ | ⬜ | ⬜ | |
| 14 | `snt_map_extracts` | | ⬜ | ⬜ | ⬜ | |
| 15 | `snt_healthcare_access` | | ⬜ | ⬜ | ⬜ | |
| 16 | `snt_dhs_indicators` | | ⬜ | ⬜ | ⬜ | |
| 17 | `snt_dhis2_incidence` | | ⬜ | ⬜ | ⬜ | |
| 18 | `snt_dhis2_quality_of_care` | | ⬜ | ⬜ | ⬜ | |
| 19 | `snt_seasonality_cases` | | ⬜ | ⬜ | ⬜ | |
| 20 | `snt_seasonality_rainfall` | | ⬜ | ⬜ | ⬜ | |

Each run cell: the tick and the run ID. Each Notes cell: the first `[ERROR]`, the `[WARNING]`s
worth keeping, the country variant used (if any).

## 4. Checks on the candidate's outputs

| Check | Result | Notes |
|---|---|---|
| One dataset per slug (no duplicate, no suffixed slug) | ⬜ | |
| Every published table has a `YEAR` column (R21) | ⬜ | |
| Every published column name is UPPERCASE (R10) | ⬜ | |
| Each pipeline that ran wrote its HTML report | ⬜ | |

## 5. Comparison with the reference

Final summaries compared: ⬜ · result (`PASS`, or the number of problems):

| Dataset / file | Line from `compare_summaries.py` | Explained by |
|---|---|---|
| | | |

Every `FAIL` line has a row, and each row names its cause: a change in this repo since
`snt_development` (file and commit or architecture decision record), a change in `snt_development`
after the import snapshot, or a country variant. A row with no cause is a finding.

## 6. Known issues accepted

| Issue | Backlog item | Why it does not block |
|---|---|---|
| | | |

## 7. Verdict

⬜ **Verified on real data** · ⬜ **Not verified** (why):

## Release-notes row

| Country | DHIS2 instance | Data period | Pipelines run | Not run (why) | Compared with |
|---|---|---|---|---|---|
| `<CC>` | | | n / 20 | | `snt_development@<sha>` |
