---
name: release
description: Cut, verify and promote a release of snt-stratification — the pre-cut checklist, cutting a pre-release candidate (v0.x.y, or vX.Y.Z-rc.N from v1.0.0 on), verifying it in each supported country (a fresh candidate workspace beside a reference workspace on the old snt_development pipelines, deployer, checker, then all 20 SNT pipelines run in both and compared, with a per-country record kept in ignore/ and copied to a private repo on request), and promoting a verified rc to a full release with the verified countries in its notes. Use when asked to cut, tag, test, verify or promote a release, or to plan the next one.
---

# Release

This file is the procedure. The reasons behind it are in the docs it links, so don't restate them:
the release train ([`ARCHITECTURE.md` §1.4](../../../docs/ARCHITECTURE.md#14-release-train), ADR
0037), how candidates are verified ([ADR 0052](../../../docs/decisions/0052-candidates-verified-against-reference-workspaces.md)),
where their records are kept ([ADR 0053](../../../docs/decisions/0053-verification-records-copied-to-a-private-repo.md)),
tags that never move ([`release_strategy.md`](../../../docs/bootstrap/release_strategy.md#release-tags-are-never-moved)),
the release assets ([`release_manifest.md`](../../../contracts/release_manifest.md#release-assets-beside-the-manifest)),
the deployer ([`deployer.md`](../../../docs/bootstrap/deployer.md)), the checker's modes
([`checker.md`](../../../docs/bootstrap/checker.md) §4) and pre-releases in reports (ADR 0034).

A release deploys nothing on its own. It changes a workspace only when someone runs the deployer
there, and no country workspace runs from this repo yet (root rule 2).

## Who runs what

| Who | Runs |
|---|---|
| **The maintainer** | Every `git` and `gh` write (R19), every `openhexa` CLI command, [`push_reference.py`](push_reference.py), creating workspaces and connections, uploading files and `SNT_config.json`, editing the config, using the two webapps (3.14), approving. |
| **You, the main session** (not a subagent) | Read-only `git` and `gh` commands. Pipeline runs through the OpenHEXA connector, and checking them: run messages, dataset versions, columns, HTML reports. [`wait_runs.py`](wait_runs.py), [`wait_files.py`](wait_files.py), [`workspace_fetch.py`](workspace_fetch.py), [`compare_summaries.py`](compare_summaries.py) and [`check_config.py`](check_config.py). Filling in the report (§3.1), and copying the record to the private repo's clone after a yes (next section). |

- **Run pipelines only in the workspaces named in the report's header**: the candidate and the
  reference of the country being verified. The connector also sees the live country workspaces
  (`bfa-snt-process`, `cmr-snt-process`, …): never start a run there. If the maintainer's own
  instructions forbid you to run pipelines, ask before the first run.
- **Read-only `git`/`gh`**: run them when your settings allow them without asking (the
  maintainer's git-ignored `.claude/settings.local.json`); otherwise propose them.
- **Every command you hand over** has literal values: replace `<tag>`, `<sha>`, `<cc>` and the
  other placeholders, and start with a `cd`. A pasted `<…>` is a shell redirect.

## How to guide the maintainer

"The maintainer" is whoever runs the verification with you. Write to all of them like this from the
first message, without being asked: many have never done a release.

**One message = one step**, built like this one:

```markdown
**Now:** give the candidate workspace its configuration (3.2, step 4) · ~2 min\
**Next:** the deploy connection\
**Done so far:** workspace, image, DHIS2 and climate connections

1. Open [Datasets of the candidate](https://app.openhexa.org/workspaces/snt-v100-rc1-bfa-test/datasets).
2. Create a dataset named **SNT_CONFIGURATION**.
3. Add a version holding [the candidate's SNT_config.json](ignore/v1.0.0-rc.1_verification/BFA/REDOP/config/candidate/SNT_config.json).

⚠️ The reference has a file of the same name: take the one in `config/candidate/`.

You should see the dataset with one version and one file. Say **done**, or tell me what differs.
```

- At most about 7 lines of steps. Each value to copy is in bold.
- **Every action in OpenHEXA has a link to its exact page**, with the real workspace in it (table
  below), and every file to upload has a link to the local file. Never only "go to Connections".
- ⚠️ only where a mix-up is likely: the two `SNT_config.json`, the two workspaces, a live workspace.
- Ask a question only at the step that needs the answer, one at a time, with the file to open.
- While a run goes on (ERA5 and magic glasses can take hours), say "Nothing to do: I continue on my
  own in ~X min", and wait as below.

**After each "done", check the result yourself**, then say in one line what you found and give the next
step. If it differs, say what you see and how to fix it; don't go on. The pages start with
`https://app.openhexa.org/workspaces/<slug>`:

| Action | Page | Check, with the connector |
|---|---|---|
| Workspace created | `https://app.openhexa.org/workspaces` | the workspace exists under the exact slug of the report |
| Image set | `/settings` | `dockerImage` |
| Connections | `/connections` | same name and slug in both workspaces, type, field names. Values are hidden: a wrong password shows only at the first run |
| Candidate's config | `/datasets`, then `/datasets/snt-configuration/from/<slug>` | slug `snt-configuration`; the latest version holds `SNT_config.json`, with the size in bytes of the local file |
| Files uploaded | `/files/configuration`, `/files/data/dhs/raw`, … | exact name and size in bytes, or `wait_files.py` |
| Pipelines pushed | `/pipelines` | the number of pipelines: 20 in the reference (`push_reference.py --dry-run`) |
| A run to look at | `/pipelines/<code>/runs/<run id>` | `wait_runs.py` |
| Webapps installed | `/webapps` | both there, private |

**Every `git push` you hand over names its branch** (`git push origin <branch>`), after you have checked
which branch is checked out. When the maintainer says it is pushed, check that it arrived: these two
must print the same SHA. "Pushed" without this check has been wrong before.
```bash
git rev-parse HEAD
gh api repos/<owner>/<repo>/commits/<branch> --jq .sha
```

## Waiting

You do the waiting. For everything a script can see, start the script in the background, in the same
turn, and go on when it ends: the end of a background command wakes you. Both scripts run from the repo
root and only read.

| To wait for | Start in the background |
|---|---|
| the two runs of a step of 3.11 | `wait_runs.py`, with `--label` and `--out` as in 3.11: it also checks and compares them |
| any other run (3.5–3.10) | `conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/wait_runs.py <slug>:<run id>`: check the step's expected last lines in its "last INFO line(s)"; `--info 10` shows more |
| files the maintainer uploads (3.2, 3.3) | `conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/wait_files.py <folder> <file name> <file name> --in <reference slug> <candidate slug>` |
| an external server that is down (3.11) | `until curl -sSf -o /dev/null -m 20 https://data.worldpop.org/GIS/Population/; do sleep 300; done`, here for WorldPop |

- `wait_files.py` ends when each file is in both workspaces under that exact name and with the same
  size. When you know the right size, write `<file name>:<bytes>`.
- Closing the session stops these scripts, not the runs in OpenHEXA. Tell the maintainer so before the
  first long wait. In the next session, start the script again with the same run IDs, from the report.

## Fresh sessions

A country takes days, and in a long session you lose track without noticing. You can't see how full the
session is, so go by these moments. Suggest a fresh session:
- after the setup (3.10, or 3.8 where 3.9 and 3.10 are not run);
- after pipeline 11 of 3.11;
- before the final comparison (3.12);
- before 3.14, once per candidate;
- as soon as the conversation has been summarised automatically, or you contradict the report.

Each time, in this order:
1. Bring the report up to date.
2. Write `handoff.md` beside it, whole, from [`handoff_template.md`](handoff_template.md).
3. Follow-up work found so far goes where it lasts (next section), never only in the handoff or the
   message.
4. Give the maintainer this message to paste in a new session, with its values filled in. They may also
   go on in this one: then continue.
   ```text
   Continue verifying <tag> in <CC> (<INSTANCE>) with the release skill. Read ignore/<tag>_verification/<CC>/<INSTANCE>/handoff.md first, then report.md in the same folder. Jira: <key>. Next: <step>.
   ```

**When you start from a handoff:** read it and the report, start the waiting scripts again for the runs
in progress, check that `snt_development`'s `main` has not moved (3.3), then go on with its next step.
Where the two files disagree, the report wins.

**Keep the session short.** Read a pipeline's parameters from the downloaded code, not from OpenHEXA,
which returns the whole source:
```bash
sed -n '/^@pipeline(/,/^def /p' ~/snt-release-work/<tag>/snt-stratification-<tag>/pipelines/snt_dhis2_extract/pipeline.py
sed -n '/^@pipeline(/,/^def /p' ~/snt-release-work/snt_development-<sha>/snt_dhis2_extract/pipeline.py
```
Read a run through `wait_runs.py`, which counts repeated messages once and prints the last 5 INFO
lines, rather than listing its messages.

## The verification record

Everything recorded about a candidate is written locally first, in the git-ignored
`ignore/<tag>_verification/`:

```
decision.md                    one per candidate, from decision_template.md (§4, §5)
cut_record.md                  commit, assets and expected counts (§2)
release_notes.md               at promotion (§5)
webapps_and_support.md         one per candidate, from webapps_support_template.md (3.14)
support/                       files fetched in 3.14: never copied
<CC>/<INSTANCE>/               country code and DHIS2 instance, in capitals: BFA/REDOP
  report.md                    the report (§3.1)
  checker_verification.json    the checker's report (§3.8)
  config/                      live/, reference/ and candidate/, each with its SNT_config.json (§3.2, §3.3)
  reference_files/             country files uploaded to the reference, if any (§3.3);
                               not copied, since it can be rebuilt from the tag
  snapshots/                   the summaries of §3.11 and §3.12
  handoff.md                   session notes, if any: never copied
```

Always both levels, even when a country has one instance. The instance is its short name, as in the
report's header.

A copy goes to the private repo `BLSQ/snt-release-verification`, only when the maintainer says yes.
Its clone is expected beside this repo, at `../snt-release-verification`. If it is missing, hand over,
from the repo root:
```bash
gh repo clone BLSQ/snt-release-verification ../snt-release-verification
```
If that fails for lack of access, they ask @sPuntinG for it. Verification goes on meanwhile, and the
record stays local: say so.

**Push the report.** Only after an explicit yes, or when the maintainer says *push the report*. It may
be incomplete. One country and instance at a time, from the repo root:

1. Scan the files, update the clone, then copy. `git pull` comes first because someone else may have
   pushed; run it yourself only if the maintainer agreed to it, otherwise hand it over.
   ```bash
   grep -rnEi 'token|password|api_key|secret|https?://[^ "]*@' ignore/<tag>_verification/<CC>/<INSTANCE> --include='*.md' --include='*.json' --exclude=handoff.md
   git -C ../snt-release-verification pull
   mkdir -p ../snt-release-verification/<tag>/<CC>/<INSTANCE>
   rsync -rv --prune-empty-dirs --exclude='handoff.md' --include='*/' --include='*.md' --include='*.json' --exclude='*' ignore/<tag>_verification/<CC>/<INSTANCE>/ ../snt-release-verification/<tag>/<CC>/<INSTANCE>/
   ```
   **Expected from the scan:** only the report's own "no tokens" line. Read every other hit, and stop
   if it is a credential. The scan cannot see data values: check that no `.json` or `.md` holds any.
   Never add `--delete`.
2. In the clone's `README.md`, add this country's row, or update it: the result is "in progress" while
   the report has no verdict, and the decision is "open" until §4 or §5.
3. Show the list of copied files, then hand over the `git add`, `git commit` and `git push origin main`
   commands for the clone, starting with a `cd` to it. Everyone pushes to `main`; there is no pull
   request. Then check that the push arrived ("How to guide the maintainer"), with
   `git -C ../snt-release-verification rev-parse HEAD` and the repo `BLSQ/snt-release-verification`.

**The candidate's own files** are copied by a separate command, only in §4 and §5, so that pushing a
country never overwrites a newer `decision.md`. Same order: scan, pull, copy, list, commands.
```bash
grep -nEi 'token|password|api_key|secret|https?://[^ "]*@' ignore/<tag>_verification/*.md
git -C ../snt-release-verification pull
rsync -dv --include='decision.md' --include='cut_record.md' --include='release_notes.md' --include='webapps_and_support.md' --exclude='*' ignore/<tag>_verification/ ../snt-release-verification/<tag>/
```

A closed record is not rewritten: add what is found later as a dated note.

**Follow-up work** is written down the day it is found:
- a defect or a gap in this repo: [`BACKLOG.md`](../../../docs/BACKLOG.md). The record links to it by
  code and title;
- anything else left to do for this verification or this skill: a comment on the release's Jira ticket,
  named in the report's header. Show the maintainer the text, and post it after their yes.

**The reminder.** Show this text, word for word, after 3.3, after 3.10 (after 3.8 where 3.9 and 3.10
are not run), after pipelines 4, 9, 11, 16 and 20 of 3.11 (run or skipped), after 3.12 and after 3.14:

> Stopping for the day? Everything is saved locally. If you want a copy in the repo too, say *push the report*.

It needs no answer: go on with the next step.

## 0. Name the release

| Kind | Name | Marked |
|---|---|---|
| Candidate before `v1.0.0` | `v0.x.y` (`v0.1.0` exists) | pre-release |
| Candidate from `v1.0.0` on | `vX.Y.Z-rc.N`, `N` from 1 | pre-release |
| Full release | `vX.Y.Z`, only by promoting a verified rc (§5); only @sPuntinG can create the tag | full |

`v0.x.y` releases are never promoted. A webapp-only fix is a patch release (ADR 0037).
**A published tag never moves and is never deleted.** The `v*` tag ruleset enforces this. If a
candidate is wrong, give it a failure note (§4) and cut the next number.

The previous release is where the change list of §1.3 starts:
`gh release list --repo BLSQ/snt-stratification --limit 5`.

## 1. Before cutting

1. **The commit is `main`'s remote head, and CI is green on it.**
   ```bash
   gh api repos/BLSQ/snt-stratification/commits/main --jq .sha
   gh run list --repo BLSQ/snt-stratification --workflow ci.yaml --commit <sha>
   ```
   The `ci` run on that SHA must be `success`. Always tag that SHA,
   never a local working tree: `tools/build_manifest.py` reads files from disk, so a local build
   proves nothing about the tag ([`sandbox.md`](../../../docs/bootstrap/sandbox.md), "Two traps").
2. **The tag does not exist yet.** `gh release view <tag> --repo BLSQ/snt-stratification` must
   answer `release not found`, and `git ls-remote --tags origin <tag>` must print nothing. If the
   tag exists without a release, `gh release create` attaches to that tag and **silently ignores
   `--target`**. The ruleset forbids deleting the tag, so burn the number and pick the next one.
3. **What changed since the previous release**, for the release notes (§2):
   ```bash
   git log --oneline <previous tag>..<sha> -- pipelines shared/r webapps catalogs
   ```
   §3.12 explains differences with a different list: everything this repo changed compared with
   `snt_development`.
4. **Stale country variants: re-based or accepted.** In the log of the `ci` run from 1.1 (its ID is
   the `ID` column of `gh run list`):
   ```bash
   gh run view <run id> --repo BLSQ/snt-stratification --log | grep -E "country notebook\(s\) checked|\[WARNING\] pipelines/"
   ```
   Each `[WARNING]` names a variant whose generic notebook has changed since the variant was last
   aligned with it, or whose fork point was never recorded. For each one, the maintainer either has
   it re-based first (a pull request ending with `python tools/check_country_variants.py --stamp`),
   or accepts the gap: name the accepted ones in the release notes (§2), and expect that country's
   candidate to run the stale variant in §3.11.
5. **Optional, when `release.yaml` or `tools/build_*` changed since the last release:** dry-build
   the assets. Actions → `release` → Run workflow on `main`, version `v0.0.0-test`. This creates no
   release; download the `release-assets-v0.0.0-test` artefact from the run's page.

## 2. Cut the candidate

```bash
gh release create <tag> --repo BLSQ/snt-stratification --target <sha> --prerelease --title "<tag>" --notes "<what changed, one line per item>"
```

The format of release notes is not settled ([REL-5](../../../docs/BACKLOG.md#rel-5)). A short list of
the changes from §1.3 is enough. Then check that the release built its assets:

```bash
gh run list --repo BLSQ/snt-stratification --workflow release.yaml --limit 2
gh release view <tag> --repo BLSQ/snt-stratification --json isPrerelease,assets --jq '.isPrerelease, .assets[].name'
```

**Expected:** `true`, then `release_manifest.json`, `snt-stratification-<tag>.tar.gz` and one
`webapp-<name>-<tag>.zip` per bundle in `webapps/*/app/` (today: `config_editor` and `orchestrator`). If the `assets`
job failed:
- with no code at fault (a runner or network error), re-run it. `--clobber` replaces whatever was
  attached;
- because of the code, fix it in a pull request and cut the next number.

Then download the release into a folder outside the repo that survives a restart (`/tmp` does not). The
expected counts for §3 come from its manifest:

```bash
mkdir -p ~/snt-release-work/<tag> && cd ~/snt-release-work/<tag>
gh release download <tag> --repo BLSQ/snt-stratification --pattern 'release_manifest.json' --pattern 'snt-stratification-<tag>.tar.gz' --clobber
tar xzf snt-stratification-<tag>.tar.gz
python3 -c "
import collections, json
m = json.load(open('release_manifest.json'))
p = m['pipelines']; z = sum(len(v['zip_files']) for v in p.values()); f = len(m['filesystem_files'])
print(len(p), 'pipelines', dict(collections.Counter(v['kind'] for v in p.values())))
print(f, 'filesystem files +', z, 'files in pipeline versions =', f + z, 'checker entries')"
```

`v0.1.0` gave 25 pipelines (20 `snt`, 2 `support`, 3 `bootstrap`) and 90 + 169 = 259 entries.
Below, **P** stands for the pipeline count, **F** for the filesystem-file count, **E** for the
entry count and **W** for the webapp count (the manifest's `webapps`; 2 since the config editor
moved into `app/`).

## 3. Verify in each supported country

Verify in each supported country listed in the
[`README.md`](../../../README.md#-supported-countries) (provisional,
[VAR-8](../../../docs/BACKLOG.md#var-8)), so that its country variants and hooks actually run
([ADR 0046](../../../docs/decisions/0046-country-variants-in-the-repo.md)). Per country, use two
workspaces:
- **candidate:** a new workspace for this candidate and country, never reused, because the deployer
  cannot delete strays ([`deployer.md`](../../../docs/bootstrap/deployer.md) §7.5; ADR 0032, one
  workspace per release). Slug from the tag and the country code: `snt-v100-rc1-bfa-test`. A slug
  cannot be changed later;
- **reference:** a workspace running the old `snt_development` pipelines, the code live countries
  run, at one recorded commit of its `main` (ADR 0052). Slug `snt-v100-ref-bfa`. It is set up once
  per country and kept across the release's candidates; each candidate runs §3.11 in it again, so
  that both extracts are taken together. Never deploy a candidate into it.

A second DHIS2 instance of the same country needs its own two workspaces: add the instance to both
slugs, `snt-v100-rc1-ner-nmdr-test` and `snt-v100-ref-ner-nmdr`.

The maintainer names, per country, the pipelines to skip and why (no reporting rate by dataset in
that DHIS2, no DHS survey, no population file, …). Whenever a step is skipped, now or during 3.11, say
at once which later steps it blocks
([`DATA_ARCHITECTURE.md` §4.2](../../../docs/DATA_ARCHITECTURE.md#42-run-order-and-dependencies)) and
in which country they will be tested instead. Record all of it in the report's header.

Per country, run 3.1–3.6, 3.8 and 3.11–3.13; 3.7, 3.9 and 3.10 in one candidate workspace are
enough, since they do not depend on the country, and 3.14 runs once per candidate, in the first
country. A country whose DHIS2 connection or configuration
cannot be had is not verified for this release: name it in 3.13.

**What can run in parallel.** After 3.2, do 3.4 first, which is short. Then you run
3.5–3.10 in the candidate while the maintainer sets up the reference (3.3). Don't mix 3.3 and 3.4:
`openhexa workspaces add` changes the active workspace, the one every later push goes to.

**3.1 Open the report and prepare the configs.** Copy [`report_template.md`](report_template.md) to
`ignore/<tag>_verification/<CC>/<INSTANCE>/report.md` and fill in its header with the maintainer: the
DHIS2 instance and connection name, the data period, both slugs, the pipelines to skip. You start
runs only in the two workspaces of that header. Tick each item as it is done, in every later step.
Tell the maintainer that the record can also be copied to the private repo, and that you will ask at
the end (3.13).

**Read the country's file now**, if there is one: `countries/<CC>.md` beside this file, for example
[`countries/NER.md`](countries/NER.md). It holds what only that country needs, under the step it
belongs to: extra setup, known failures, expected differences. Apply each section at its step. When a
verification finds something that holds for one country only, write it there, not in this file.

Then prepare what the setup needs, before the maintainer uploads anything:
1. **The old code**, downloaded once: 3.3 and 3.12 both use it. Take the head of `snt_development`'s
   `main`, unless the report of an earlier candidate already records the reference's SHA. Record it as
   `snt_development@<sha>`.
   ```bash
   gh api repos/BLSQ/snt_development/commits/main --jq .sha
   mkdir -p ~/snt-release-work/snt_development-<sha> && gh api repos/BLSQ/snt_development/tarball/<sha> | tar xz -C ~/snt-release-work/snt_development-<sha> --strip-components=1
   ```
2. **The live config**, as `config/live/SNT_config.json` in the country's record. If
   `~/.openhexa.ini` already holds a token for the live workspace, fetch it yourself. This lists the
   workspaces that have one, without the tokens:
   ```bash
   python3 -c "import configparser, pathlib; i = configparser.ConfigParser(); i.read(pathlib.Path.home() / '.openhexa.ini'); print(sorted(i['workspaces']))"
   conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/workspace_fetch.py config <live slug> ignore/<tag>_verification/<CC>/<INSTANCE>/config/live --from files
   ```
   `--from files`, because the live workspace runs the old pipelines, which read
   `configuration/SNT_config.json`. The script prints the size, for the report. Without a token, the
   maintainer downloads that file from the live workspace's Files. If a script says that a token is
   refused, don't have them add the live workspace to the CLI: it would become the active one for
   pushes.
3. **The reference's config**, as `config/reference/SNT_config.json`: the live one, unchanged, if the
   check below accepts it. A live config with an older structure is rejected
   ([ADR 0054](../../../docs/decisions/0054-reference-config-adapted-when-rejected.md); the country's
   file says if its config is known to be). Then
   start from the reference config of the country's last verified candidate, in the private repo, or
   complete the live one. Keep the live country settings, DHIS2 IDs and slugs.
4. **The candidate's config**, as `config/candidate/SNT_config.json`: the reference's, with its 11 old
   dataset keys renamed as in the table of
   [ADR 0049](../../../docs/decisions/0049-dataset-key-is-the-uppercased-slug.md) (the slugs stay the
   same), and any `SUSP_ / TEST_ / CONF_ / PRES_PREGNANT_WOMAN` indicator key renamed to
   `…_PREGNANT_WOMEN` ([ADR 0051](../../../docs/decisions/0051-pregnant-women-spelled-plural.md)). The
   comparison with the reference then shows those routine columns under their new names. Its
   `COUNTRY_CODE` must be the country's: it decides which variants run.

   A country may already have a workspace on this repo's pipelines, a demo for example, whose
   `SNT_CONFIGURATION` dataset holds a config with the new keys. If the maintainer proposes to use it
   instead, fetch it (the latest version, or the one named with `--version <name>`):
   ```bash
   conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/workspace_fetch.py config <that workspace's slug> ignore/<tag>_verification/<CC>/<INSTANCE>/config/candidate --from dataset
   ```
   Record in the report the workspace and the version's name and id that the script prints. Then
   check it as below: against the reference, anything but the renamed keys is a difference to show the
   maintainer.
5. **Check both.** `--lib` is the `snt_lib` version the pipelines install, the ref after
   `snt_utils.git@` in `snt_dhis2_extract/requirements.txt` of each download (today `release-v1` for the
   old code, `v2.1.0` for the candidate):
   ```bash
   conda run -n snt-stratification python3 .claude/skills/release/check_config.py ignore/<tag>_verification/<CC>/<INSTANCE>/config/reference/SNT_config.json --lib release-v1 --like ignore/<tag>_verification/<CC>/<INSTANCE>/config/live/SNT_config.json
   conda run -n snt-stratification python3 .claude/skills/release/check_config.py ignore/<tag>_verification/<CC>/<INSTANCE>/config/candidate/SNT_config.json --lib v2.1.0 --like ignore/<tag>_verification/<CC>/<INSTANCE>/config/reference/SNT_config.json
   ```
   **Expected:** `VALID` twice. Between the candidate and the reference, only renamed indicator keys may
   differ. If the reference differs from the live config, sum up the differences for the maintainer, get
   their yes, and note it in the report.

**3.2 Set up the candidate workspace** (the maintainer). In this order, one message each, checked after
each "done":
1. Create the workspace, with the slug of the report as its name, then Settings → General → **Image** `blsq/openhexa-blsq-r-environment:latest`. A fresh workspace has
   no R image until you set it, and every R pipeline needs it.
2. Connections → the country's DHIS2 connection, **with the same name in both workspaces**. Its
   slug is a pipeline parameter.
3. Connections → New → **Custom**, the Climate data store connection for ERA5: one field `api_key`
   (`key` works too), marked secret, holding the CDS API key. Same name in both workspaces.
4. Datasets → the config, as in the
   [how-to](../../../contracts/snt_config/README.md#snt-configuration-dataset): create the dataset
   `SNT_CONFIGURATION`, check its slug is `snt-configuration`, and upload the **candidate's**
   `SNT_config.json` (3.1) as a new version.
5. Connections → New → **Custom**, name `openhexa-deploy`, one field `token`, marked secret. Its value is the
   workspace token shown under Pipelines → Create → "From OpenHEXA CLI"
   ([`openhexa_deployment.md`](../../../docs/bootstrap/openhexa_deployment.md) §7.3b).
6. Only where the country has one, the user population `.csv`, the same file in both workspaces. Wait
   for it with `wait_files.py` ("Waiting").

The DHS survey files are needed only at step 16 of 3.11, so ask for them while 5–11 run, not now: four
zips of the latest survey, the `HR`, `PR`, `KR` and `BR` files ending in `SV.ZIP` (for Burkina Faso
`BFHR81SV.ZIP`, `BFPR81SV.ZIP`, `BFKR81SV.ZIP`, `BFBR81SV.ZIP`), copied from the live workspace's
`data/dhs/raw/` to the same folder in both
([`snt_dhs_indicators` readme](../../../pipelines/snt_dhs_indicators/readme.md#inputs)).

**3.3 Set up the reference workspace** (the maintainer; once per country and release).
1. As 3.2 steps 1–3 and 6: workspace, image, DHIS2 connection, Climate data store connection, files.
2. Files → `configuration/`: upload the **reference's** `SNT_config.json` (3.1), with the old key names:
   the old code reads it there. Add the live workspace's `configuration/SNT_metadata.json`, as it is.
   Without it, the HTML reports of steps 10 and 17 are missing in the reference (the data is not
   affected). If the live workspace has none, use `deprecated/configuration/SNT_metadata.json` of the
   old code. The candidate does not need it.

   **Country files.** Some old pipelines read a country's notebook from the workspace's Files, where
   neither the push nor `Pull scripts` puts it. The country's file (3.1) lists each one, with how to
   make the copy and where it goes; upload them now.
3. Save the workspace's token (Pipelines → Create → "From OpenHEXA CLI"). Hand this block over alone: it
   asks for the token, and anything pasted after it would be taken as the answer.
   ```bash
   conda activate snt-stratification
   openhexa workspaces add snt-v100-ref-bfa
   ```
4. Push the 20 SNT pipelines from the old code downloaded in 3.1, with
   [`push_reference.py`](push_reference.py), from this repo's root. It takes the workspace from its first
   argument, not from the active one, and asks nothing:
   ```bash
   conda activate snt-stratification
   python3 .claude/skills/release/push_reference.py snt-v100-ref-bfa ~/snt-release-work/snt_development-<sha>
   ```
   **Expected last line:** `20 of 20 pipelines are in snt-v100-ref-bfa at snt_development@<short sha>.`
   If some are missing, run it again: it creates only those. Run it yourself with `--dry-run`, which
   pushes nothing, to check the result at any time.

The reference's notebooks and shared R come from GitHub, not from the push: each run with **`Pull
scripts` ON** fetches them from `snt_development`'s `main`. So before each reference run, check that
`main` has not moved: `gh api repos/BLSQ/snt_development/commits/main --jq .sha` must print the
recorded SHA. If it moved, stop and tell the maintainer. The 20 pipelines must then be **updated**, not
created: download the new commit as in 3.1, and they run the command of step 4 with the new folder and
`--update`. The report records the new SHA, and the runs since are repeated.
`Pull scripts` never delivers a country variant ([ADR 0003](../../../docs/decisions/0003-country-variants-outside-pull-scripts.md)),
so the reference runs the generic notebooks only, plus the country files uploaded in step 2.

End with the reminder.

**3.4 Push the deployer to the candidate by hand, from the release's tarball** (the maintainer). A
fresh workspace has no deployer, and its template carries the last published tag, not this candidate.
Two blocks, handed over one at a time: the first asks for the token, the same as in 3.2.
```bash
conda activate snt-stratification
openhexa workspaces add <candidate slug>
```
```bash
cd ~/snt-release-work/<tag>
conda activate snt-stratification
openhexa pipelines push ~/snt-release-work/<tag>/snt-stratification-<tag>/pipelines/snt_workspace_deployer --name <tag>
```
**Don't pass `--code`.** In a fresh workspace it fails with `Pipeline with code '…' not found`, because
`--code` only selects an existing pipeline. Without it the CLI asks which pipeline to update: choose the
number of the line "Create a new … pipeline" (`1` in an empty workspace). Then check that the question
names the candidate, and answer `Y`. **Expected:** code `snt-workspace-deployer`. The version may be
named `v1` despite `--name` (that happened at `v0.1.0`), which is fine: 3.6 relabels it.

**3.5 Deployer, dry run.** Run `snt-workspace-deployer` with GitHub repository
`BLSQ/snt-stratification`, Release tag `<tag>`, OpenHEXA API connection `openhexa-deploy`, Backup existing files
on and **Dry run on**. **Expected:** a pre-release warning, "would …" lines, then
`Pipelines: P inspected, none registered (dry run).`, a `DRY RUN would create webapp …` line per
webapp, and the last line `Webapps: W inspected, none changed (dry run).` Nothing changes.

**3.6 Deployer, for real** (Dry run off). **Expected:** the same warning and no error.
- `Pipelines: P/P deployed.`, then `Webapps: W/W installed or up to date.`, and the last line
  `Wrote release marker: … (BLSQ/snt-stratification@<tag>).`. The bootstrap pipelines are
  included, because a pre-release target counts as newer than the latest full release (ADR 0042).
- Webapps → `snt-config-editor` and `snt-pipelines-orchestrator-cockpit`, both private, with the
  scopes of their `webapps/<name>/webapp.json` (API access tab). The config editor opens. Before
  `create_pipeline_cards` has run, the orchestrator explains the missing catalog (W3), which is
  expected; run `create-pipeline-cards` once (no parameters), reload, and it boots
  ([ADR 0048](../../../docs/decisions/0048-workspace-deployer-installs-the-webapps.md)).
- The deployer itself logs "already up to date, skipped" if 3.4 named it `<tag>`, or
  `… (same files, relabelled)` if 3.4 named it `v1`.
- Pipelines → P pipelines, codes `snt-<name>`, each current version named `<tag>`.
- Files → `pipelines/…` and `shared/r/…` (F files), plus `.snt_release` naming `<tag>` and
  `BLSQ/snt-stratification`.

**3.7 Same tag again.** **Expected:** every pipeline logs "already up to date, skipped", and so does
every webapp ("already serves release `<tag>`'s bundle, skipped"); `Pipelines: P/P deployed.`,
`Webapps: W/W installed or up to date.`, the marker line last, and no new pipeline or webapp
versions appear.

Run 3.8–3.10 **before** 3.11, because the pipelines' report files show up as `untracked`.

**3.8 Checker, verification mode.** Run `snt-workspace-checker` with Target release tag **empty**,
then download its report:
`python3 .claude/skills/release/workspace_fetch.py file <candidate slug> snt_status/status_latest.json ignore/<tag>_verification/<CC>/<INSTANCE>`.
Rename the file it writes, `<candidate slug>__status_latest.json`, to `checker_verification.json`.
**Expected:** `mode` `verification`, target `<tag>`
read from the marker, `match` on all E entries, `errors` empty.

**3.9 Checker, attribution mode** (Target release tag `none`). Attribution leaves pre-releases out
unless one is the target (ADR 0034). Messages log `Left out … pre-release(s)`, naming `<tag>`.
- **Before any full release exists:** `best_fit` null, the F files `untracked`, and every pipeline
  "No release describes this pipeline" (as at `v0.1.0`).
- **After one exists:** the best fit is a full release, and the files this candidate changed do not
  match it ([`checker.md`](../../../docs/bootstrap/checker.md) §5.1 for the statuses).

What this step proves is the mode switch and the pre-release rule; 3.8 already scored every file.

**3.10 Single-pipeline deployer, dry run.** Run `snt-pipeline-deployer` on one changed pipeline (else
`snt_dhis2_extract`), Release tag `<tag>`, `openhexa-deploy`, Pull R scripts on, Dry run on. **Expected:** only
files under `pipelines/<that pipeline>/` are listed. The shared R line reads
`Shared R library (shared/r/, …): all N file(s) match release <tag>.`, and it logs "No .snt_release
marker written". Nothing changes. End with the reminder, then suggest a fresh session ("Fresh sessions").

**3.11 Run the 20 SNT pipelines, in both workspaces.** In the order of
[`DATA_ARCHITECTURE.md` §4.2](../../../docs/DATA_ARCHITECTURE.md#42-run-order-and-dependencies); the
table below adds the parameters and which alternative runs last. Run each step in both workspaces, and
compare it, before the next one, so that a problem shows at the step that caused it. Use identical
parameters, except:
- reference: **`Pull scripts` ON**, every run (its label varies: "Pull scripts", "Pull notebooks
  from repository");
- candidate: **`Use custom notebooks` OFF**, every run, so it runs this release's own notebooks.

Start the two extracts within minutes of each other, because DHIS2 data moves. Find each pipeline's
ID with the connector: the candidate's codes are `snt-<name>`; the reference's come from the push,
so find them by name. Steps 12–16 need only step 2, so run them alongside 5–11 to save time.

| # | Pipeline | Parameters (others at their defaults) |
|---|---|---|
| 1 | `snt_dhis2_extract` | DHIS2 connection (its slug); Period start and end, e.g. `202301`, `202412`; Overwrite on |
| 2 | `snt_dhis2_formatting` | |
| 3 | `snt_user_population` | only with a population file: User population file, its path |
| 4 | `snt_dhis2_population_transformation` | Population source `DHIS2` (`User-provided` if 3 ran); the Part 1–3 fields empty |
| 5 | `snt_dhis2_outliers_imputation_iqr` | |
| 6 | `snt_dhis2_outliers_imputation_median` | |
| 7 | `snt_dhis2_outliers_imputation_path` | |
| 8 | `snt_dhis2_outliers_imputation_magic_glasses` | slow |
| 9 | `snt_dhis2_outliers_imputation_mean` | last of the five: later steps read its output |
| 10 | `snt_dhis2_reporting_rate_dataset` | |
| 11 | `snt_dhis2_reporting_rate_dataelement` | last of the two: incidence reads its output |
| 12 | `snt_era5_climate_data` | Climate data store connection; long |
| 13 | `snt_worldpop_extract` | Year start and end: the extract's years |
| 14 | `snt_map_extracts` | Year start and end: as in 13 |
| 15 | `snt_healthcare_access` | Year: the year before the current one (its report reads that year's raster whatever you pick) |
| 16 | `snt_dhs_indicators` | only where there is a DHS survey: ask for its four zips first (3.2) |
| 17 | `snt_dhis2_incidence` | N1 method `PRES`; Routine data `imputed`; Population `DHIS2`; the rest empty |
| 18 | `snt_dhis2_quality_of_care` | Data action `imputed` |
| 19 | `snt_seasonality_cases` | |
| 20 | `snt_seasonality_rainfall` | |

"Run reporting only" stays off everywhere. Alternative methods overwrite each other's outputs
([ADR 0002](../../../docs/decisions/0002-alternative-methods-last-run-wins.md)), hence the
order of 5–9 and 10–11: never start one of them before the previous one is compared. Write the
parameters used in the report. Show the reminder after 4, 9, 11, 16 and 20, and suggest a
fresh session after 11.

**At each step**, start both runs, write their IDs in the report, then start this in the background. The
label is the step number and a short name:
```bash
conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/wait_runs.py <reference slug>:<run id> <candidate slug>:<run id> --label 05_iqr --out ignore/<tag>_verification/<CC>/<INSTANCE>/snapshots
```
It waits for both runs, prints their warnings and errors and their last INFO lines, and compares the
datasets they published.
Record in the report the status, the first `[ERROR]`, the `[WARNING]`s worth keeping and the result,
read as in 3.12. Then start the next step, without waiting for the maintainer, unless a line below says
to stop:
- **`FAIL`:** find the cause (3.12) before the next step. **`FAIL present in A: …, in B: …`** means the
  two published under different slugs. Stop and tell the maintainer, as for two datasets of the same
  name in one workspace.
- **`CHECK … published no dataset version`:** the step has not passed, even if its status is `success`.
  Read its warnings: an external server may be down (below).
- **`PASS` on step 13 with a warning `Error retrieving WorldPop data for <CC> <year>`:** 13 publishes
  without the years it could not download, so the step has not passed if any year is named. Run it again
  in both when the server answers.
- **`CHECK … wrote no HTML report`:** a finding if only the candidate misses it.
- **`CHECK … the latest version is …`:** a later run has replaced the dataset, so this step can no
  longer be compared. Run it again in both.
- **`CHECK candidate: … no YEAR column`** (R21) or **`not uppercase`** (R10): a finding for
  [`BACKLOG.md`](../../../docs/BACKLOG.md), not a failed verification, if the reference misses it too.

**When a run fails:**
- **Country notebooks.** A candidate run that uses a variant logs a `[WARNING]` naming it, and its
  `NOTEBOOK_OVERRIDES` lists it with `SOURCE` `country_variant`; in a country without variants it is
  empty. The reference never runs one.
- **The same failure in both** (same first `[ERROR]`) comes from code the two share, not from this
  candidate. Record it, and don't go on to a step that needs it until it is settled.
- **A failure in only one** is a finding. Stop and read that run's Messages.
- **Known to one country.** The country's file (3.1) lists the failures already known there, and
  what to do with each.

**When an external server is down.** Steps 12 (Copernicus), 13–15 (WorldPop) and 14 (Malaria Atlas
Project) download from servers nobody here controls. Go on with the steps that don't need that server,
and wait for it in the background ("Waiting"). For WorldPop:
- **13 needs the server**, even when the files are already there. If it stays down, skip 13 and name the
  country that will test it. There, run 13 before 14 and 15, with no file copied by hand, so that the
  download itself is tested.
- **14 and 15 can run without it**, from population files the maintainer copies to
  `data/worldpop/rasters/` in both workspaces. The names must be exact, with the country code in
  lowercase and one file per year: `bfa_pop_2022_CN_100m_R2025A_v1.tif`. 14 needs every year of its
  period, 15 the year of its `Year` parameter. The
  [`snt-testing` workspace](https://app.openhexa.org/workspaces/snt-testing/files) has files for Burkina
  Faso and the Democratic Republic of the Congo, in the same folder. Record in the report that the
  files were copied.

**3.12 Compare the outputs.** Suggest a fresh session first ("Fresh sessions"). Verification asks one
question: is there a difference between the two workspaces that nobody can explain? Whether the values
look right for the country is a separate question, outside this procedure. Summarise both workspaces and compare them:
```bash
python3 .claude/skills/release/workspace_fetch.py summary <reference slug> final ignore/<tag>_verification/<CC>/<INSTANCE>/snapshots
python3 .claude/skills/release/workspace_fetch.py summary <candidate slug> final ignore/<tag>_verification/<CC>/<INSTANCE>/snapshots
python3 .claude/skills/release/compare_summaries.py ignore/<tag>_verification/<CC>/<INSTANCE>/snapshots/<reference slug>__final_summary.json ignore/<tag>_verification/<CC>/<INSTANCE>/snapshots/<candidate slug>__final_summary.json
```
A full summary of a real country takes about 15 minutes: run it in the background.

The script prints `FAIL` for **any** difference: a missing dataset or file, and for a table its
columns, types, row count or values. A `FAIL` is a question, not a verdict. This step **passes** when
every `FAIL` line is explained in the report's §5. The explanation is what differs between the two codes, not this release's log. List it per
pipeline: diff the old code (3.1) against the release (§2).
```bash
diff -rq ~/snt-release-work/snt_development-<sha>/pipelines/snt_dhis2_incidence ~/snt-release-work/<tag>/snt-stratification-<tag>/pipelines/snt_dhis2_incidence
diff -q ~/snt-release-work/snt_development-<sha>/snt_dhis2_incidence/pipeline.py ~/snt-release-work/<tag>/snt-stratification-<tag>/pipelines/snt_dhis2_incidence/pipeline.py
diff -rq ~/snt-release-work/snt_development-<sha>/code ~/snt-release-work/<tag>/snt-stratification-<tag>/shared/r
```
For each file that differs, find why: in this repo, `git log --oneline -- <that path>` and the
architecture decision records it cites; in `snt_development`, the changes since the import snapshot
(its SHA is in the [`README.md`](../../../README.md#-provenance) provenance table):
`gh api repos/BLSQ/snt_development/compare/<snapshot sha>...<sha> --jq '.commits[].commit.message'`.
A difference that no file explains is a finding.

Two kinds of file never have the same bytes. The script checks them by content, and their harmless
differences print `ok`:
- `{CC}_shapes.geojson`: its top-level `name` holds a random temporary file name. Everything else must
  be equal, the shapes and their order included;
- `{CC}_parameters.json`: the run time differs, and the candidate records settings the old code does
  not (configuration version, notebooks replaced, `USE_CUSTOM_NOTEBOOKS` instead of `PULL_SCRIPTS`).
  They are listed on the line. Any other setting that differs is a `FAIL`: usually the two runs did
  not get the same parameters.

Tables with indicators ADR 0051 renamed (`SUSP_ / TEST_ / CONF_ / PRES_PREGNANT_WOMEN` in the
candidate, `…_WOMAN` in the reference), as columns or as values of a long table's `INDICATOR` column,
differ as they are. `workspace_fetch.py` also describes them under the old names, and the script
compares that too: the line goes on with `after renaming B back (…)`, and prints `ok` if the tables are
then the same, in any column order. `columns same, in another order` on such a line is expected when
the two configs list the indicators in another order (compare them, 3.1). Only renamed tables are let
off their column order. A pair to rename that is not ADR 0051's is given to both summaries with
`--rename NEW=OLD`.

A `FAIL` to expect: a country variant the candidate ran makes its outputs differ (the reference runs
the generic notebook).

End with the reminder.

**3.13 Close the report.** Fill in its known issues, verdict and release-notes row. A country is
**verified** when 3.11 ran (skips named) and 3.12 passed. Name what was not verified:
a country, the extract, the webapps (checked once per candidate, in 3.14), the stale variants
accepted in §1.4. Reports and summaries
hold only paths, counts and hashes, but they stay in `ignore/`: never commit them to this repo.

Then ask: **"The report is complete. Push it to `snt-release-verification`?"** On a yes, follow
"Push the report" above. On a no, say that the record exists only on this computer.

**3.14 Webapps and support pipelines.** Once per candidate, in the candidate workspace of the first
country, after its 3.12: the trim pipeline needs the outputs of 3.11, and nothing here may change
what 3.12 compares. Copy [`webapps_support_template.md`](webapps_support_template.md) to
`ignore/<tag>_verification/webapps_and_support.md` and fill it in as you go. You run the pipelines,
in the candidate only; the maintainer uses the two webapps. Files you fetch go in
`ignore/<tag>_verification/support/`, which is not copied: the record holds what matters.

Every pipeline reads its config from the latest version of `SNT_CONFIGURATION`, so this step ends
with the candidate's own `SNT_config.json` as the latest version again (check 2). Record the one there
now. **Expected:** the same hash twice.
```bash
conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/workspace_fetch.py config <candidate slug> ignore/<tag>_verification/support/before --from dataset
sha256sum ignore/<tag>_verification/support/before/SNT_config.json ignore/<tag>_verification/<CC>/<INSTANCE>/config/candidate/SNT_config.json
```

1. **Config editor** (the maintainer). Webapps → `snt-config-editor` → **Load draft file…**, the
   candidate's `SNT_config.json` (3.1); accept the prompt about a file with no `_EDITOR_METADATA`.
   Change nothing, acknowledge the warnings if it asks (note them), then **Publish to
   SNT_CONFIGURATION**. **Expected:** the editor shows the new version's name, and the version holds
   `SNT_config.json` and `SNT_config.log.json`. Fetch it as above, into `support/editor`, and compare:
   ```bash
   python3 -c "import json, sys; a, b = (json.load(open(f)) for f in sys.argv[1:]); print('same content' if a == b else 'DIFFERENT')" ignore/<tag>_verification/support/editor/SNT_config.json ignore/<tag>_verification/<CC>/<INSTANCE>/config/candidate/SNT_config.json
   ```
   The bytes differ, since the editor writes the file again in its own key order and indentation.
   **Expected:** `same content`. `DIFFERENT` is a finding about the editor: record which keys differ,
   and go on, since check 2 restores the file.
2. **`snt_config_publish` by hand, same bytes.** Run `snt-config-publish` with **SNT_config.json
   content** = the whole text of the candidate's `SNT_config.json`, exactly as in the file, and the
   log empty. **Expected:** success, and a new version holding `SNT_config.json` only. Fetch it into
   `support/after` and `sha256sum` it beside the candidate's file: the same hash. This is now the
   latest version, the "Config after" line of the record.
3. **`snt_config_publish` by hand, a broken config:** the same with
   `{"SNT_CONFIG": {"COUNTRY_CODE": "<CC>"}}`. **Expected:** the run fails with an `[ERROR]` listing
   the missing keys, and the dataset's latest version is still the one of check 2 (connector).
4. **Orchestrator** (the maintainer). Webapps → `snt-pipelines-orchestrator-cockpit`: it boots and
   shows the cards (`create_pipeline_cards` ran in 3.6). From the card of `snt_seasonality_cases`,
   they start a run with **Run reporting only** on, the rest as offered. **Expected:** you find the
   run with the connector, its parameters are the card's, it ends in success (`wait_runs.py`), and
   `SNT_SEASONALITY_CASES` gets no new version.
5. **`snt_metadata_json_trim`.** Run `snt-metadata-json-trim` with **Master list version** `<tag>`.
   Not the default `latest`: it reads `main` while there is no full release, then the last full
   release, and neither is this candidate's list. **Expected:** success, and a new version of
   `SNT_METADATA` with `SNT_metadata_trimmed.json` and `SNT_metadata_trimmed_report.json`. Read the
   report:
   ```bash
   conda run --no-capture-output -n snt-stratification python3 .claude/skills/release/workspace_fetch.py file <candidate slug> pipelines/snt_metadata_json_trim/output/SNT_metadata_trimmed_report.json ignore/<tag>_verification/support
   python3 -c "
   import collections, json
   r = json.load(open('ignore/<tag>_verification/support/<candidate slug>__SNT_metadata_trimmed_report.json'))
   m = json.load(open('$HOME/snt-release-work/<tag>/release_manifest.json'))
   print(r['MASTER']['REF_RESOLVED'], '| hash as in the manifest:', r['MASTER']['SHA256'] == m['repository_files']['catalogs/SNT_metadata_master.json'])
   print(r['N_LAYERS_KEPT'], 'of', r['N_LAYERS_INPUT'], 'layers kept;', dict(collections.Counter(d['REASON'] for d in r['DROPPED'])))"
   ```
   **Expected:** `<tag> | hash as in the manifest: True`, and no layer dropped as
   `CONFIG_KEY_MISSING` (rc.1's defect, fixed by SNT25-733) or `CHECK_FAILED`. Record the counts; the
   other drops follow from what was not run. For scale: 43 of 85 kept in `ner-nmdr-202612` on
   2026-12-15.
6. **Bootstrap pipelines:** covered by 3.5–3.10 of that country's report. Tick the row.

The step passes when every row is ✅ or a known issue accepted, and the "Config after" hash is the
"Config before" one. Fill in the verdict. A failure is handled as for a country (§4). Then go on with
that country's 3.13.

## 4. If verification fails

Fix the problem in a pull request, merge it, and cut the next number (`v0.x.y+1`, or `rc.N+1`) from
§1, in a new candidate workspace; the reference stays. Never move or reuse the tag. Leave the failed
release as a pre-release and label it, so nobody later mistakes it for a broken workflow:
```bash
gh release edit <tag> --repo BLSQ/snt-stratification --notes "Failed verification: <one line>. Superseded by <next tag>."
```

Failed candidates are recorded too. Copy [`decision_template.md`](decision_template.md) to
`ignore/<tag>_verification/decision.md`, fill it in with the maintainer, and ask whether to push it
("The candidate's own files" above), together with any country report not pushed yet. In the private
repo's `README.md`, the decision of each of this candidate's rows becomes "superseded by <next tag>".

## 5. Promote a verified rc to a full release

Only a `vX.Y.Z-rc.N` that passed §3 can be promoted. Create a **new** release `vX.Y.Z`, not a
pre-release, on **the exact commit of that rc**. Don't untick "pre-release" on the rc itself.

1. Find the rc's commit and check `vX.Y.Z` is free (§1.2):
   ```bash
   gh api repos/BLSQ/snt-stratification/commits/vX.Y.Z-rc.N --jq .sha
   ```
2. Write the notes to `ignore/vX.Y.Z-rc.N_verification/release_notes.md`: the changes since the
   previous full release, then the verified countries, with the release-notes row of each country's
   report, then the release-notes line of the 3.14 record. Say **verified on real data**, never
   "guaranteed":
   ```markdown
   Promotes vX.Y.Z-rc.N (same commit).

   ## Verified on real data with vX.Y.Z-rc.N, <month year>

   | Country | DHIS2 instance | Data period | Pipelines run | Not run (why) | Compared with |
   |---|---|---|---|---|---|
   | BFA | NMDR | 2023-01 → 2024-12 | 18 / 20 | DHS indicators (no survey data); reporting rate by dataset (none in this DHIS2) | old templates, `snt_development@<sha>` |

   Webapps and support pipelines: basic checks passed in `snt-v100-rc1-bfa-test`.
   ```
   The notes hold no URLs and no credentials.

   Copy [`decision_template.md`](decision_template.md) to `ignore/vX.Y.Z-rc.N_verification/decision.md`
   and fill it in with the maintainer. Ask whether to push it, the notes and
   `webapps_and_support.md` ("The candidate's own files" above).

   **Check that the record is in the private repo, on GitHub and not only on this computer.** Each
   command must print a SHA, otherwise stop: no promotion without its record. Run the last once per
   verified country and instance.
   ```bash
   gh api repos/BLSQ/snt-release-verification/contents/<rc tag>/webapps_and_support.md --jq .sha
   gh api repos/BLSQ/snt-release-verification/contents/<rc tag>/decision.md --jq .sha
   gh api repos/BLSQ/snt-release-verification/contents/<rc tag>/<CC>/<INSTANCE>/report.md --jq .sha
   ```
   A SHA only proves that some version is there. `git hash-object <local file>` prints the same one
   when the pushed copy is the current one; if it differs, push again.

   Then the maintainer cuts the release, from the repo root:
   ```bash
   gh release create vX.Y.Z --repo BLSQ/snt-stratification --target <rc sha> --title "vX.Y.Z" --notes-file ignore/vX.Y.Z-rc.N_verification/release_notes.md
   ```
   A full release fires `published`, which runs the assets job as in §2, and `released`, which runs
   [`push_templates.yaml`](../../../.github/workflows/push_templates.yaml): one job per pipeline,
   each publishing a new template version from `snt-templates` to every auto-updating workspace
   ([ADR 0045](../../../docs/decisions/0045-how-the-new-templates-are-published.md)). The push jobs
   wait in the `templates` environment until @sPuntinG approves the run: on the run page, **Review
   deployments** → tick `templates` → **Approve and deploy**
   ([ADR 0050](../../../docs/decisions/0050-merge-and-release-restricted-in-github.md)). One approval
   covers only the jobs waiting at that moment and the 25 jobs arrive in batches, so **repeat it until
   no job shows "Waiting for review"**. Expect every job green; re-run a failed one alone ("Re-run
   failed jobs"). A pipeline new since the last release fails until it is published as a template by
   hand once. A `push_templates` run nobody meant to start (a release unticked from "pre-release" by
   mistake) is stopped with **Cancel workflow**, which also stops the jobs still waiting.
3. **Same files as the rc.** Download both manifests into separate folders. Their `files` must be
   equal, and only `version` may differ:
   ```bash
   mkdir -p /tmp/snt-promote/rc /tmp/snt-promote/full && cd /tmp/snt-promote
   gh release download vX.Y.Z-rc.N --repo BLSQ/snt-stratification --pattern 'release_manifest.json' --dir rc --clobber
   gh release download vX.Y.Z --repo BLSQ/snt-stratification --pattern 'release_manifest.json' --dir full --clobber
   python3 -c "
   import json
   a, b = (json.load(open(d + '/release_manifest.json')) for d in ('rc', 'full'))
   print('files equal:', a['files'] == b['files'], '| webapps equal:', {k: v['files'] for k, v in a['webapps'].items()} == {k: v['files'] for k, v in b['webapps'].items()})"
   ```
4. **In one of the rc's candidate workspaces**, deploy `vX.Y.Z`. **Expected:** no pre-release
   warning, and every pipeline `… (same files, relabelled)`; the bootstrap ones too, since the target
   is now the latest full release. Then run the checker twice. With an empty tag, expect `match` on
   all E entries. With `none`, expect best fit `vX.Y.Z`: this is the first time attribution can score
   a release, so check it.
5. Record the promotion in `decision.md` and, as a dated note, in each country's report, with the
   `push_templates` run's result. Until Phase 8 no country runs from this repo, so only workspaces
   subscribed to the new templates change. Then offer the push again: the reports, the candidate's own
   files, and "promoted as vX.Y.Z" in the decision column of the private repo's `README.md`.
