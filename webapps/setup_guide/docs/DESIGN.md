# SNT Setup Guide — design

What the prototype is for, what it does and does not do, and the assumptions it rests on. How to
upload, preview and change it: [`../README.md`](../README.md). The step content itself (texts,
links, values) lives only in the `SetupGuide` object of [`../design/index.html`](../design/index.html).

## Purpose

A new user lands in an empty OpenHEXA workspace and has to end up with a working SNT setup and a
first DHIS2 extraction. Without the guide, that takes a Bluesquare person walking them through it.
The guide replaces "click this tab, then that button" with a button that opens the exact page,
plus short instructions for only what the user must do there. The prototype tests whether that is
enough for someone new.

Later, when OpenHEXA can copy workspaces, each new user may start from a basic SNT workspace that
already has the image, the deployer and this guide. Until then, setting the image and installing
the deployer stay user steps, so the guide can be tried on what works today.

## Scope

- **In:** from an empty workspace to the orchestrator, ready to run the first extraction; the
  Climate Data Store connection for ERA5, as a separate card outside the progress count.
- **Out:** creating the OpenHEXA account, organisation or workspace (not settled yet).
- **Out:** anything after the hand-over to the orchestrator. Guiding the user from there,
  including "no config yet → open the config editor" and "pipeline list missing → run
  `create_pipeline_cards`", is the orchestrator's job.
- **Never:** restating OpenHEXA's interface click by click where a page can be linked instead.

## How it works

- **A static webapp, one file, no permissions.** It makes no API call. Links are built from
  `window.OPENHEXA.workspaceSlug`, which OpenHEXA injects into every static webapp, on
  `https://app.openhexa.org` (never derived from the webapp's own `*.openhexa.io` host). Opened
  from disk, the page asks for the workspace address or slug once.
- **Progress is a tick per step, kept in the browser** (`localStorage`, key
  `snt_setup_guide.progress.<workspace slug>`), with a Reset button. It survives closing the
  browser; it does not follow the user to another browser or computer, is not shared with
  colleagues, and is lost in a private window or when site data is cleared. The page says so.
- **Built so live checks can replace ticks later.** A webapp with read permissions on pipelines,
  datasets and files could see some steps done for itself (deployer installed and last run
  succeeded, config published, extraction succeeded); the image and the connections would stay
  manual ticks, because no webapp permission can read them
  ([`OPENHEXA_WEBAPP_RUNTIME.md`](../../../docs/OPENHEXA_WEBAPP_RUNTIME.md#allowed_operations-scopes)).
  Each card's tick is the slot such a check would fill. Launching pipelines from the guide was
  ruled out: it would hide the OpenHEXA run form users need afterwards.
- **Written for readers with ADHD.** Each card is a numbered list of short actions, one per line,
  verb first, each button at the action that needs it; values to type in `code` with a Copy
  button; important words in bold; the same icons throughout (🔗 open, 📋 copy, ✅ done,
  ⚠️ careful, 🔁 if it doesn't work). Beside the actions, using the full width, a side box: why the
  step exists, what to watch out for, how to tell it worked, what to do if it fails. The next step
  is open and marked; the others are collapsed.
- **English only**, like the config editor's released version.

## Assumptions not yet checked

Each one, if wrong, leaves a user stuck on a step.

- **Ticks survive across days** in an OpenHEXA static webapp. The config editor keeps its drafts
  the same way; it has not been tested over a week.
- **OpenHEXA button labels** not checked in the interface: *Run*, *Create → From OpenHEXA CLI*.
- **The Editor role is enough** to set the image and to add a connection, not only Admin.
- **The template link** `…/templates/snt_workspace_deployer/` was copied from the interface, while
  [`OPENHEXA_WEBAPP_RUNTIME.md`](../../../docs/OPENHEXA_WEBAPP_RUNTIME.md) says template pages use
  the template's display name. The display name and the pipeline name "SNT Workspace Deployer"
  (steps 3 and 4) are also unconfirmed.
- **The Home page renders** the Markdown link as a clickable link.
- **New tabs, the clipboard and the Reset confirmation** work inside the frame OpenHEXA serves the
  webapp in.
- **The Copernicus pages behind login:** the terms-of-use button at the bottom of the ERA5-Land
  download form, and the token on `/profile` (taken from a third-party guide). Someone with an
  account should click through the ERA5 card once.
