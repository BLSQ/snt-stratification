# Webapps and support pipelines: `<tag>`

Template for the `release` skill, step 3.14. One per candidate. The agent copies it to
`ignore/<tag>_verification/webapps_and_support.md` and fills it in from the runs it reads and from
what the maintainer reports in the chat. It stays in `ignore/` and is never committed to
snt-stratification; it is copied to `BLSQ/snt-release-verification` with the candidate's own files
(§4, §5). Write only names, counts, run IDs and hashes here: no data values, no tokens, no URLs with
credentials.

Ticks: ✅ done and as expected · ❌ failed or unexpected (say why) · ⏭ skipped (say why) · ⬜ not yet.

## Header

| Field | Value |
|---|---|
| Candidate | `<tag>`, commit `<sha>` |
| Done on | (YYYY-MM-DD) |
| Jira ticket | (where follow-up work goes) |
| Workspace | `snt-v100-rc1-<cc>-test` (the candidate workspace of the first country, after its 3.12) |
| Config before 3.14 | `SNT_CONFIGURATION` version (name), sha256 of its `SNT_config.json` |
| Config after 3.14 | version (name), sha256: must equal the line above |

## Checks

| # | What | Result | Run ID | Notes |
|---|---|---|---|---|
| 1 | Config editor: opens, loads the candidate's config, publishes it | ⬜ | | version name; warnings acknowledged, if any; content same as the candidate's file, or the differences |
| 2 | `snt_config_publish` by hand, the candidate's file: same bytes | ⬜ | | version name, sha256 |
| 3 | `snt_config_publish` by hand, a broken config: stops, no version | ⬜ | | first `[ERROR]` |
| 4 | Orchestrator: boots, shows the cards, starts a run | ⬜ | | cards shown; pipeline started and its parameters |
| 5 | `snt_metadata_json_trim` on the candidate's master list | ⬜ | | version name of `SNT_METADATA` |
| 6 | Bootstrap pipelines: deployer, checker, single-pipeline deployer | ⬜ | n/a | 3.5–3.10 of the country's report |

## Trim report

| Field | Value |
|---|---|
| `MASTER.REF_RESOLVED` | `<tag>` |
| `MASTER.SHA256` = the manifest's `repository_files` hash | ⬜ |
| Layers kept / in the list | n / N |
| Dropped, by `REASON` | (e.g. `FILE_NOT_FOUND` 12, `DATASET_NO_VERSION` 5) |

No layer may be dropped as `CONFIG_KEY_MISSING` or `CHECK_FAILED`.

## Known issues accepted

| Issue | Backlog item (code · title) | Why it does not block |
|---|---|---|
| | | |

## Verdict

⬜ **Basic checks passed** · ⬜ **Failed** (why):

Release-notes line: Webapps and support pipelines: basic checks passed in `<workspace>`.
