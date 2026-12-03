# `webapps/config_editor/` — the config editor

Web app that produces a valid `SNT_config.json` for the SNT pipelines, aimed at country teams who
know DHIS2 but not JSON. Ticket SNT25-661.

## Read these first, in this order

| File | What it is |
|---|---|
| [`docs/PRODUCT_SPEC.md`](docs/PRODUCT_SPEC.md) | **What we are building.** Scope, storage design, validation model, form structure, acceptance criteria. Start here. |
| [`contracts/snt_config/config_analysis_notes.md`](../../contracts/snt_config/config_analysis_notes.md) | **The schema contract.** What "valid" means, per-field rules, traps. Source of truth. |
| [`contracts/snt_config/config_field_matrix.md`](../../contracts/snt_config/config_field_matrix.md) | Field-by-field across the 5 existing countries — what is fixed vs variable. |
| [`contracts/snt_config/SNT_config.skeleton.json`](../../contracts/snt_config/SNT_config.skeleton.json) | The exact shape and key order the app must emit. The one copy, shared with the pipelines. |

Do not restate schema facts in new files — link to the analysis docs instead. They are maintained;
copies drift.

## Current state

[`app/index.html`](app/index.html) is the editor, in English: one standalone file, and the version
people use. Each release carries it as `webapp-config_editor-<tag>.zip`. Installed as a private
OpenHEXA webapp, it publishes valid configs to the `SNT_CONFIGURATION` dataset by running the
[`snt_config_publish`](../../pipelines/snt_config_publish/readme.md) pipeline
([ADR 0047](../../docs/decisions/0047-config-editor-publishes-to-snt-configuration.md)); opened from
disk, it only downloads. [`design/index_FR.html`](design/index_FR.html) is its French copy (only
user-facing text differs). It is in no release. Change both files together, by hand.

**Where it is heading:** one app with an English/French switch like the orchestrator's, which
retires `design/index_FR.html` ([EDIT-1](../../docs/BACKLOG.md#edit-1)), and a multi-file bundle
(html + css + js, no build step) as the orchestrator is
([EDIT-2](../../docs/BACKLOG.md#edit-2)).

**Deploying it:** a private static webapp whose only file is `index.html`, with the scopes
`PIPELINES_READ` and `PIPELINES_RUN`, in a workspace where `snt_config_publish` is installed. The
English editor is installed by `snt_workspace_deployer` from the release, at the slug
`snt-config-editor` with the name and scopes in [`webapp.json`](webapp.json)
([ADR 0048](../../docs/decisions/0048-workspace-deployer-installs-the-webapps.md)); the same run
installs `snt_config_publish`. The French copy is uploaded by hand, as `index.html`, into a webapp
with **another name**, e.g. "SNT Config Editor FR": the deployer replaces whatever sits at
`snt-config-editor`. The webapp writes nothing itself: OpenHEXA is removing webapp writes
([runtime notes](../../docs/OPENHEXA_WEBAPP_RUNTIME.md#allowed_operations-scopes)).

## Decisions already made — do not relitigate

- **v1 is new configs only.** No import of existing `SNT_config.json`. (Loading back a draft *this
  app wrote* is different and is in scope.)
- **No DHIS2 connection in v1.** No UID → name resolution, no pyramid validation.
- **An OpenHEXA web app CAN write to the workspace filesystem.** v1 ships in two steps: step 1 is
  download-only (proof of concept), step 2 saves into the workspace. Both are v1. Spec §7. **The save target is now the `SNT_CONFIGURATION` dataset**, not
  `/configuration`: the pipelines read the latest version of that dataset
  ([ADR 0043](../../docs/decisions/0043-config-read-from-snt-configuration-dataset.md); note at the
  top of spec §6).
- **How step 2 writes** ([ADR 0047](../../docs/decisions/0047-config-editor-publishes-to-snt-configuration.md)):
  `DatasetStore` runs the `snt_config_publish` pipeline with the file and its log as parameters
  (`config_json`, `editor_log_json`), follows the run, and shows the version name or the
  pipeline's `[ERROR]`. The pipeline does the rest: `validate_config()`, the dataset's slug and name
  checks (creating it if missing), and the version `SNT_{CC}_{YYYYMMDD_HHMM}` (UTC) holding
  `SNT_config.json` + `SNT_config.log.json`. `DatasetStore` is used only when `window.OPENHEXA` is
  set; otherwise `LocalStore` downloads. **Lockstep:** the parameter codes, the log line the editor
  reads the version name from (`as version '…'`) and the pipeline's name live in both
  [`pipeline.py`](../../pipelines/snt_config_publish/pipeline.py), `app/index.html` and
  `design/index_FR.html`; change them together.
- **All persistence goes through the `ConfigStore` interface** (spec §7). No form or validation code
  may touch `localStorage`, `fetch`, or a path directly.
- **`SNT_config.json` is published only when valid**, as a new version of `SNT_CONFIGURATION`.
  Drafts never reach that dataset: they stay in the browser, with a download.
- **Metadata placement:** `_EDITOR_METADATA` inline in drafts, stripped on promotion and written to a
  `.log.json` sidecar for valid files. Spec §6.3.
- **Indicator keys:** the skeleton's 18, plus a free-text "other key" escape hatch that warns.
- **DHIS2 instance:** the app asks which DHIS2 connection the UIDs came from and records its slug
  in `_EDITOR_METADATA` + the sidecar (`source: "manual"`) — **never in the config payload.** The
  pipeline takes its connection as a run parameter; the skeleton has no field for one. Provenance,
  not configuration. Spec §4.1. OpenHEXA webapps can no longer read a workspace's connections, so
  the slug is typed by hand, not picked from a dropdown. The risk this leaves open (config and
  connection can drift apart) is [CFG-6](../../docs/BACKLOG.md#cfg-6).
- **Checksums:** SHA-256. `config_sha256` (payload without `_EDITOR_METADATA`) in both the metadata
  and the sidecar; `file_sha256` (exact file bytes) in the sidecar only. Spec §6.6.

## Upstream alignment — read before touching validation

This app shares **no code** with the SNT pipelines; it reimplements their rules. Spec §12 lists
every upstream component relied on and what breaks here if it changes. The critical one:
`validate_config()` now exists twice — Python upstream (`snt_lib`) and JavaScript here. Spec §12.2
option 2 keeps them in agreement: the conformance fixtures in
[`contracts/snt_config/fixtures/`](../../contracts/snt_config/README.md#conformance-fixtures--fixtures)
run through the real `validate_config()` in CI, and the JS validator must run the same folder when
it is built.

Do not edit [`SNT_config.skeleton.json`](../../contracts/snt_config/SNT_config.skeleton.json) to suit the app.
It is the pipelines' contract; a change there is a pipeline change too. Spec §12.3.

## Rules the code must not break

1. Every indicator value is a **JSON list**, never a bare string. A string flattens into
   one-character UIDs and passes `validate_config()`. The UI must make this unrepresentable.
2. UID validation is **permissive**: `^[A-Za-z0-9]{11}$` or `^[A-Za-z0-9]{11}\.[A-Za-z0-9]{11}$`.
   A UID **may start with a digit**. Never require a leading letter.
3. Emit `_PREGNANT_WOMEN` (plural) everywhere: `POP_PREGNANT_WOMEN` under population and
   `SUSP_ / TEST_ / CONF_ / PRES_PREGNANT_WOMEN` under routine indicators. A draft that still has
   the old singular `*_PREGNANT_WOMAN` keys is read back under the new names (`LEGACY_IND_KEYS`)
   ([ADR 0051](../../docs/decisions/0051-pregnant-women-spelled-plural.md)).
4. Emit `_UNDER_5` / `_ABOVE_5` spellings only — never `_UNDER5`.
5. Always emit all 15 dataset identifiers, all 8 population keys, all three top-level sections.
6. Never emit a key the skeleton does not define into a **valid** `SNT_config.json`.
7. Timestamps are UTC ISO 8601. Always.

## Open questions — ask, don't guess

Listed in spec §11. The live one that affects code: `REPORTING_RATE_PRODUCT_UID` semantics are
unresolved (dataset UIDs vs indicator UIDs), so collect it as a free UID list and enforce nothing.

Assumptions that can only be checked **outside this repo** — upstream code, the OpenHEXA platform,
the SNT team — are registered in [`docs/EXTERNAL_CHECKS.md`](docs/EXTERNAL_CHECKS.md) with what
breaks if each is wrong. None of them block building. Add to it rather than guessing.

## Conventions

- Prose docs wrap at 100 columns.
- Reference files as markdown links, not backticked paths.
