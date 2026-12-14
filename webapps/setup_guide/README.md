# SNT Setup Guide (prototype)

A one-page OpenHEXA webapp that takes a new user from an empty workspace to the SNT orchestrator in
7 steps: set the image, create the `openhexa-deploy` connection, install and run the workspace
deployer, create the DHIS2 connection, publish the config, open the orchestrator. Each step is a
short list of actions with a button to the exact OpenHEXA page, the values to copy, and a side box
saying why the step exists and how to tell it worked. A last card sets up the Copernicus Climate
Data Store connection for ERA5. Ticks are kept in the browser, per workspace.

> **Status: prototype, in no release.** The page lives in [`design/`](design/), not in `app/`: a
> release ships only `webapps/<name>/app/` folders (`webapp_bundles()` in
> [`tools/build_manifest.py`](../../tools/build_manifest.py)), so the workspace deployer never
> installs it. It is uploaded by hand into a test workspace, like the French config editor.
> Design, scope and open assumptions: [`docs/DESIGN.md`](docs/DESIGN.md).

## Put it in a workspace

1. OpenHEXA → the workspace → **Web apps** → new web app, type **Static**.
2. Name **SNT Setup Guide**, **private**: only workspace members need it.
3. Upload the single file [`design/index.html`](design/index.html) as `index.html`. No
   permissions (API access scopes) are needed: the page calls no API.
4. Note the slug OpenHEXA gives the app (in its address, usually `snt-setup-guide`).
5. Workspace **Home** page → edit → add this line, with the workspace's slug in place of
   `my-first-snt-workspace`:

   ```markdown
   **New here? [Start with the SNT workspace setup guide](https://app.openhexa.org/workspaces/my-first-snt-workspace/webapps/snt-setup-guide/)**
   ```

## Preview it without OpenHEXA

Open `design/index.html` in a browser from disk. It asks once for the workspace address or slug,
so the links point somewhere real; "Change workspace" in the header asks again.

## Change it

- The steps are in the `SetupGuide` object, in the `<script id="guide-logic">` block of
  `design/index.html`. Each card is a list of `actions` (one short line each, with an optional
  `link` button and an optional `copy` value) and a `side` box of notes (`why`, `warn`, `done`,
  `fail`). In any text, `**bold**` and `` `code` `` are rendered; nothing else is.
- The release tag shown in step 4 is `RELEASE_TAG` (`v0.4.0`). Change it when testing another
  release, and once v1.0.0 is out (an empty tag then deploys the latest full release).
- Tests, from the repo root, with Node 22 and nothing to install:

  ```bash
  node --test webapps/setup_guide/design/guide.test.mjs
  ```

  CI does not run them.
