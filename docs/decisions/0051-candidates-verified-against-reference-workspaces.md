# 0051. Release candidates are verified against reference workspaces on the old pipelines

Date: 2026-12-07
Status: Accepted (supersedes points 1 and 2 of D-19 in [`MIGRATION_PLAN.md`](../MIGRATION_PLAN.md))

## Context

D-19 (2026-11-16) settled how a candidate is verified: deploy it into a new test workspace, run the
DHIS2 chain (seven pipelines, extract to quality of care) there and in the previous release's test
workspace, and compare. That fitted `v0.1.0`, verified in Burkina Faso only.

`v1.0.0`, the first full release, is to be verified on real data in each supported country, and its
release notes are to say which ones. Two things in D-19 do not hold for that:
- **No baseline.** Only Burkina Faso has a previous release's workspace (`snt-v010-test-bootstrap`).
  The live country workspaces run the old `snt_development` code, but often older versions of it,
  with local changes, so they are no solid comparison point.
- **Seven pipelines are not the release.** A full release ships all 20 SNT pipelines.

## Decision

1. **Reference workspace.** Per country, the candidate is compared with a reference workspace,
   `snt-v100-ref-<cc>`, running the old `snt_development` pipelines at one recorded commit of its
   `main`: the 20 SNT pipelines pushed with `openhexa pipelines push` from a clone at that commit,
   and run with `Pull scripts` on, which fetches the notebooks of the same `main`. It reads the
   country's live `SNT_config.json`, with the old dataset keys. It is kept across the candidates of
   one release, and runs again with each.
2. **All 20 SNT pipelines** run in both workspaces, with the same parameters, in a fixed order
   (the `release` skill lists it). The five outlier-imputation methods and the two reporting rates
   all run, with a snapshot compared after each, since each overwrites the last
   ([ADR 0002](0002-alternative-methods-last-run-wins.md)); `mean` and the data-element reporting
   rate run last, so later pipelines read theirs. The maintainer names, per country, the pipelines
   to skip and why.
3. **Who runs what.** An agent session starts and checks the pipeline runs through the OpenHEXA
   connector, only in the candidate and reference workspaces named in that country's report. The
   maintainer runs every `git`/`gh` write and `openhexa` command, and sets up the workspaces,
   connections and configs.
4. **Report and release notes.** Each country gets a checklist report, from the template in the
   skill's folder, kept in the git-ignored `ignore/` folder. The full release's notes carry one row
   per verified country: DHIS2 instance, data period, pipelines run out of 20, those not run and
   why, and the `snt_development` commit compared with. They say "verified on real data", not
   "guaranteed".

D-19's point 3 (promotion creates a new full release on the rc's commit) stands.

## Consequences

- Every difference is explained by what this repo changed compared with `snt_development` (the
  migration, the dataset-key renames of [ADR 0049](0049-dataset-key-is-the-uppercased-slug.md),
  the fixes since), not by one release's log. That list is longer, and the skill says how to build
  it.
- The reference never runs a country variant (`Pull scripts` does not deliver one,
  [ADR 0003](0003-country-variants-outside-pull-scripts.md)), while the candidate does
  ([ADR 0046](0046-country-variants-in-the-repo.md)): a country with variants has expected
  differences.
- A merge to `snt_development`'s `main` during a verification changes what the reference pulls.
  The agent checks the commit before each reference run; if it moved, the runs since are repeated.
- More work per country: two workspaces to set up, 20 pipelines to push by hand into the reference,
  20 runs in each workspace, seven snapshots.
- The pipeline order the skill uses is also the answer to
  [DOC-1](../BACKLOG.md#doc-1), which is recorded in
  [`DATA_ARCHITECTURE.md` §4.2](../DATA_ARCHITECTURE.md#42-todo-giulia--authoritative-order--dependency-map)
  separately.

Source: discussion 2026-12-03 to 2026-12-07 (Jira SNT25-731).
