# 0049. A dataset key in `SNT_config.json` is its slug in uppercase

Date: 2026-11-16
Status: Accepted

## Context

`SNT_DATASET_IDENTIFIERS` maps a key to each workspace dataset (`"SNT_DHIS2_INCIDENCE":
"snt-dhis2-incidence"`). Every pipeline, notebook and Explorer layer names a dataset by its key. The
keys followed no rule: some had an `SNT_` prefix and some did not, `DHIS2_DATASET_EXTRACTS` was
plural and `WORLDPOP_DATASET_EXTRACT` singular, and a key often did not resemble its dataset
(`DHIS2_INCIDENCE` → the dataset shown in OpenHEXA as `SNT_DHIS2_INCIDENCE`).

This was not cosmetic. The SNT Explorer resolves a layer by looking its `SOURCE_DATA.DATASET.NAME`
up in this map, so an author who writes the dataset's name instead of its key gets a layer that
fails to load. Six of the seven entries in the 2026-09-08 `SNT_metadata.json` draft were wrong this
way ([0007](0007-snt-metadata-json-format.md)).

`snt_lib`'s `validate_config()` hard-codes the 15 required keys, so the keys cannot change without a
new `snt_lib` release.

Options weighed:

- **Keep the keys as they are.** Rejected: the mismatch keeps producing broken pointers.
- **Move the map out of the config, into a repo-shipped file** (`catalogs/snt_datasets.json`).
  Deferred, not rejected: too much work for the gain. It would change `snt_lib`'s loader, every R
  notebook and the config editor's rule 5. Nothing depends on it; if it is taken up, it is a new
  backlog item.

## Decision

1. **Each key is its dataset's slug in uppercase, with `-` turned into `_`**
   (`snt-dhis2-extracts` → `SNT_DHIS2_EXTRACTS`).
2. The map **stays in `SNT_config.json`**. The config editor still emits all 15 identifiers.
3. Eleven keys were renamed; four already fitted (`SNT_HEALTHCARE_ACCESS`,
   `SNT_SEASONALITY_RAINFALL`, `SNT_SEASONALITY_CASES`, `SNT_MAP_EXTRACTS`):

   | Old key | New key | Slug |
   |---|---|---|
   | `DHIS2_DATASET_EXTRACTS` | `SNT_DHIS2_EXTRACTS` | `snt-dhis2-extracts` |
   | `DHIS2_DATASET_FORMATTED` | `SNT_DHIS2_FORMATTED` | `snt-dhis2-formatted` |
   | `DHIS2_POPULATION_TRANSFORMATION` | `SNT_DHIS2_POP_TRANSFORMATION` | `snt-dhis2-pop-transformation` |
   | `DHIS2_REPORTING_RATE` | `SNT_DHIS2_REPORTING_RATE` | `snt-dhis2-reporting-rate` |
   | `DHIS2_OUTLIERS_IMPUTATION` | `SNT_DHIS2_OUTLIERS_IMPUTATION` | `snt-dhis2-outliers-imputation` |
   | `DHIS2_INCIDENCE` | `SNT_DHIS2_INCIDENCE` | `snt-dhis2-incidence` |
   | `DHIS2_QUALITY_OF_CARE` | `SNT_DHIS2_QUALITY_OF_CARE` | `snt-dhis2-quality-of-care` |
   | `DHS_INDICATORS` | `SNT_DHS_INDICATORS` | `snt-dhs-indicators` |
   | `WORLDPOP_DATASET_EXTRACT` | `SNT_WORLDPOP_EXTRACT` | `snt-worldpop-extract` |
   | `ERA5_DATASET_CLIMATE` | `SNT_ERA5_CLIMATE` | `snt-era5-climate` |
   | `SNT_POPULATION_USER_PROVIDED` | `SNT_POP_USER_PROVIDED` | `snt-pop-user-provided` |

4. The validator with the new names is `snt_utils` tag `v2.1.0`; every pipeline and the
   conformance test pin it. Live countries install `snt_lib` from `release-v1` and are untouched.
5. NER's three extra keys (`DHIS2_OUTLIERS_DETECTION`, `DHIS2_OUTLIERS_REMOVAL_IMPUTATION`,
   `SNT_SEASONALITY`) come from an outdated example config and are ignored.

## Consequences

- A key can be derived from the slug and back, so a wrong `DATASET.NAME` is easier to spot. A
  dataset that `snt_lib` creates gets the key as its display name; one created by hand can be named
  anything, so the key is still copied from the config, not from the UI.
- **A config written before `v2.1.0` fails `validate_config()`**: every baseline config, every live
  one, and any installed from this repo earlier. Rename its 11 keys with the table above before
  uploading it to a workspace that runs this repo.
- Done before `v1.0.0`, so no installed `v1.x` config needs a migration step.
- The field `DATASET.NAME` still holds a key, not a name: [META-5](../BACKLOG.md#meta-5).

Source: Phase 5 discussion 2026-11-16 (Giulia); backlog item CFG-1, deleted when this was
implemented.
