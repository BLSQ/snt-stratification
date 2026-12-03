# Ownership & review — who to ask about what

<!-- ▼▼▼ Update this block on every substantive edit. Keep it directly under the H1. ▼▼▼ -->

| | |
|---|---|
| **Revision** | `0.2` — who can merge to `main` is now enforced; pipeline names not yet filled in |
| **Last updated** | **2026-12-03** |
| **Status** | 🚧 **Placeholder.** Every `Responsible` cell is `_TBD_`. See [BACKLOG DOC-4](BACKLOG.md#doc-4). |
| **Owner** | @sPuntinG |

<!-- ▲▲▲ End of version block ▲▲▲ -->

Companion documents: [`../README.md`](../README.md) (start here) ·
[`../CLAUDE.md`](../CLAUDE.md) (working rules) ·
[`DATA_ARCHITECTURE.md`](DATA_ARCHITECTURE.md) (lineage)

---

## 1. The review convention

**Every change to `main` goes through a pull request, and every PR should be reviewed by a team
member.** For a change to a pipeline's analytics, that reviewer should be the person listed for
that pipeline in [§2](#2-pipeline-responsibilities).

**What GitHub enforces** ([ADR 0050](decisions/0050-merge-and-release-restricted-in-github.md)):

| Action | Who can do it |
|---|---|
| Merge a PR into `main` (CI green) | @sPuntinG, @EstebanMontandon; @bramj as backup when both are away |
| Push to `main` directly | @sPuntinG only |
| Force-push to `main`, delete it | Nobody, except @sPuntinG, who should not |
| Cut a pre-release (`v0.x.y`, `vX.Y.Z-rc.N`) | Anyone with write access |
| Cut a full release (`vX.Y.Z`) | @sPuntinG |
| Let `push_templates` publish template versions | @sPuntinG approves each run |

Anyone else opens a PR and asks one of the three to review and merge it.

The **domain reviewer** is still a **convention, not an enforced rule**: there is no `CODEOWNERS`
file — one was drafted and the team decided against it
([ADR 0005](decisions/0005-no-codeowners.md)) — and whoever merges is not always the person who
knows the method. So it holds only because people follow it. Two consequences worth stating:

- **The burden is on the author.** Requesting the right reviewer is your job, not the reviewer's.
- **Silence is not approval.** If nobody with context has read a change to `pipelines/*/code/` or
  `code/`, it has not been reviewed, regardless of how the merge button looked.

**Two review habits:**

- **A PR that resolved merge conflicts:** also review the resolution itself with
  `git show <merge-commit> --cc`. It shows only the lines that were edited by hand while merging,
  which is where silent regressions hide: the normal PR diff mixes them in with everything else.
- **A hard-won fix:** leave a short comment next to it in the code, pointing to the doc, ADR,
  BACKLOG item or Jira ticket that explains it, so a later "cleanup" does not undo it.

**Why this matters more here than in most repositories.** These pipelines compute epidemiological
indicators that inform where malaria interventions are deployed. A change that shifts a number
does not fail, does not warn, and is not caught by any test — there are none, as
[`../README.md`](../README.md) records under *Status and known limitations*. It simply produces different
districts. Treat a one-line change to a formula as a bigger deal than a hundred-line change to
orchestration.

**What needs a domain reviewer, not just any reviewer:**

| Change to | Review needed |
|---|---|
| `pipelines/*/code/*.ipynb`, `pipelines/*/utils/*.r`, `code/*.r` | The pipeline's responsible person **and** someone who understands the method |
| `deprecated/configuration/SNT_metadata.json` | Old format, no reader since `snt_assemble_results` was retired. Layers now live in `catalogs/SNT_metadata_master.json` |
| `<pipeline>/pipeline.py`, `requirements.txt`, `.github/workflows/` | Any team member |
| `docs/`, `readme.md`, `CLAUDE.md` | Any team member |

---

## 2. Pipeline responsibilities

Ask this person before changing the pipeline's analytics; ask them to review the PR.

> **`_TBD_` means the name is not recorded yet — not that nobody is responsible.** Ask
> @sPuntinG until the cell is filled in.

| Stage | Pipeline | Responsible | Backup |
|---|---|---|---|
| A | `snt_dhis2_extract` | `_TBD_` | `_TBD_` |
| **B** | `snt_dhis2_formatting` ⚠️ *the hinge — everything downstream depends on it* | `_TBD_` | `_TBD_` |
| C | `snt_dhis2_outliers_imputation_iqr` | `_TBD_` | `_TBD_` |
| C | `snt_dhis2_outliers_imputation_mean` | `_TBD_` | `_TBD_` |
| C | `snt_dhis2_outliers_imputation_median` | `_TBD_` | `_TBD_` |
| C | `snt_dhis2_outliers_imputation_magic_glasses` | `_TBD_` | `_TBD_` |
| C | `snt_dhis2_outliers_imputation_path` | `_TBD_` | `_TBD_` |
| C | `snt_dhis2_population_transformation` | `_TBD_` | `_TBD_` |
| D | `snt_dhis2_incidence` | `_TBD_` | `_TBD_` |
| D | `snt_dhis2_reporting_rate_dataelement` | `_TBD_` | `_TBD_` |
| D | `snt_dhis2_reporting_rate_dataset` | `_TBD_` | `_TBD_` |
| D | `snt_dhis2_quality_of_care` | `_TBD_` | `_TBD_` |
| D | `snt_seasonality_cases` | `_TBD_` | `_TBD_` |
| D | `snt_seasonality_rainfall` | `_TBD_` | `_TBD_` |
| A′ | `snt_era5_climate_data` | `_TBD_` | `_TBD_` |
| A′ | `snt_worldpop_extract` | `_TBD_` | `_TBD_` |
| A′ | `snt_map_extracts` | `_TBD_` | `_TBD_` |
| A′ | `snt_healthcare_access` | `_TBD_` | `_TBD_` |
| A′ | `snt_dhs_indicators` | `_TBD_` | `_TBD_` |

Stages are those of [`DATA_ARCHITECTURE.md` §1.1](DATA_ARCHITECTURE.md#11-the-pipelines-at-a-glance).

---

## 3. Cross-cutting assets

Not owned by any one pipeline; a change here affects many.

| Asset | Responsible | Note |
|---|---|---|
| `code/snt_utils.r`, `code/snt_report.r`, `code/snt_palettes.r` | `_TBD_` | Sourced by most notebooks. A signature change breaks pipelines silently. |
| `deprecated/configuration/SNT_config_<CC>.json` | `_TBD_` | Archived reference copies, examples only. The live file is `SNT_config.json` in each workspace's `SNT_CONFIGURATION` dataset. |
| `deprecated/configuration/SNT_metadata.json` | `_TBD_` | Old-format column list. Its only reader, `snt_assemble_results`, is retired. |
| `.github/workflows/push_snt_*.yaml` | `_TBD_` | Never change `workspace: "snt-development"`. |
| `CLAUDE.md`, `.claude/` | @sPuntinG | Agent guardrails and the rule Register. |
| `docs/` | @sPuntinG | Architecture, glossary, standards. |
| `snt_lib` / `snt_utils` ([external repo](https://github.com/BLSQ/snt_utils)) | `_TBD_` | **Outside this repo**, pinned to a tag — a change there reaches the pipelines only through a PR here that bumps the pin. |

**Country-specific escape hatches** exist in three forms: branches hardcoded in
`snt_dhis2_extract` (BFA, NER), `<generic_name>_<CC>.ipynb` notebook variants that run instead of
the generic notebook in one country's workspace, and `<CC>_<name>.ipynb` hooks that `pipeline.py`
calls for one country. Variants and hooks are committed beside the generic notebooks
([ADR 0046](decisions/0046-country-variants-in-the-repo.md)). Whoever owns the country engagement
should be consulted before changing any of them, or the generic notebook a variant was forked from.
Countries still on the old `snt_development` repo may hold variants that are only in their
workspace.
→ [Pipeline traps](../pipelines/CLAUDE.md#pipeline-traps) · [Country-specific notebook
variants](../pipelines/CLAUDE.md#country-specific-notebook-variants)

---

## 4. Open items

In [`BACKLOG.md`](BACKLOG.md#documentation): filling in the `_TBD_` cells ([DOC-4](BACKLOG.md#doc-4)),
confirming the licence ([DOC-5](BACKLOG.md#doc-5)) and linking a published reference for the SNT
method ([DOC-6](BACKLOG.md#doc-6)).
