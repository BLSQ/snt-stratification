"""Push the 20 old SNT pipelines to a reference workspace, for the `release` skill (SKILL.md, step 3.3).

The maintainer runs it, from the repo root, in the `snt-stratification` conda environment:

    python3 .claude/skills/release/push_reference.py <reference slug> <snt_development-<sha> folder>

It creates the pipelines the workspace does not have yet and leaves the others alone, so it can be run
again after an interruption. Each version is named ``snt_development@<short sha>``, from the folder's name.

    --update   also push a new version of the pipelines that are at another commit
    --dry-run  only say what would be done

It asks no question. It refuses any workspace whose slug is not snt-v<version>-ref-<country>. The token is
the one ``openhexa workspaces add <slug>`` saved; which workspace is active does not matter.
"""

import argparse
import re
import sys
from pathlib import Path

from openhexa.cli.api import create_pipeline, upload_pipeline
from openhexa.sdk.utils import graphql
from workspace_fetch import connect, require_access

PIPELINES = [
    "snt_dhis2_extract",
    "snt_dhis2_formatting",
    "snt_user_population",
    "snt_dhis2_population_transformation",
    "snt_dhis2_outliers_imputation_iqr",
    "snt_dhis2_outliers_imputation_median",
    "snt_dhis2_outliers_imputation_path",
    "snt_dhis2_outliers_imputation_magic_glasses",
    "snt_dhis2_outliers_imputation_mean",
    "snt_dhis2_reporting_rate_dataset",
    "snt_dhis2_reporting_rate_dataelement",
    "snt_era5_climate_data",
    "snt_worldpop_extract",
    "snt_map_extracts",
    "snt_healthcare_access",
    "snt_dhs_indicators",
    "snt_dhis2_incidence",
    "snt_dhis2_quality_of_care",
    "snt_seasonality_cases",
    "snt_seasonality_rainfall",
]
QUERY = """
query Pipelines($slug: String!, $page: Int!) {
  pipelines(workspaceSlug: $slug, page: $page, perPage: 50) {
    totalPages
    items { name code currentVersion { name } }
  }
}
"""


def checked_workspace(slug: str) -> str:
    """Refuse a workspace that is not a reference workspace.

    Parameters
    ----------
    slug : str
        The workspace slug.

    Returns
    -------
    str
        The same slug.
    """
    if not re.fullmatch(r"snt-v\d+-ref-[a-z]{3}(-[a-z0-9]+)*", slug):
        sys.exit(f"{slug} is not a reference workspace (snt-v100-ref-bfa, for example): nothing pushed.")
    return slug


def checked_source(path: str) -> tuple[Path, str]:
    """Check the download of the old code, and name the version after its commit.

    Parameters
    ----------
    path : str
        The folder, named ``snt_development-<sha>``.

    Returns
    -------
    tuple[Path, str]
        The folder, and the version name ``snt_development@<short sha>``.
    """
    folder = Path(path).expanduser().resolve()
    found = re.fullmatch(r"snt_development-([0-9a-f]{7,40})", folder.name)
    if not found:
        sys.exit(f"{folder} is not a folder named snt_development-<sha>: nothing pushed.")
    missing = [name for name in PIPELINES if not (folder / name / "pipeline.py").is_file()]
    if missing:
        sys.exit(f"{len(missing)} pipeline(s) missing from {folder}: {', '.join(missing)}. Nothing pushed.")
    return folder, f"snt_development@{found[1][:7]}"


def list_pipelines(slug: str) -> list[dict]:
    """List the pipelines of the workspace.

    Parameters
    ----------
    slug : str
        The workspace slug.

    Returns
    -------
    list[dict]
        Each pipeline's name, code and current version.
    """
    items, page, pages = [], 1, 1
    while page <= pages:
        answer = graphql(QUERY, {"slug": slug, "page": page})["pipelines"]
        items += answer["items"]
        pages = answer["totalPages"]
        page += 1
    return items


def plan(
    installed: list[dict], names: list[str], version: str, update: bool
) -> list[tuple[str, str, str | None]]:
    """Decide what to do with each pipeline.

    Parameters
    ----------
    installed : list[dict]
        The workspace's pipelines, from list_pipelines.
    names : list[str]
        The pipelines to have.
    version : str
        The version name they must be at.
    update : bool
        Whether to push a new version of those at another one.

    Returns
    -------
    list[tuple[str, str, str | None]]
        Per pipeline: its name, ``create``, ``update``, ``skip`` or ``outdated``, and its code if it exists.
    """
    steps = []
    for name in names:
        same_name = [p for p in installed if p["name"] == name]
        if len(same_name) > 1:
            sys.exit(
                f"The workspace has {len(same_name)} pipelines named {name}: delete the extra one first."
            )
        if not same_name:
            steps.append((name, "create", None))
            continue
        current = (same_name[0]["currentVersion"] or {}).get("name")
        action = "skip" if current == version else "update" if update else "outdated"
        steps.append((name, action, same_name[0]["code"]))
    return steps


def push(folder: Path, name: str, action: str, code: str | None, version: str) -> str:
    """Create or update one pipeline.

    Parameters
    ----------
    folder : Path
        The old code.
    name : str
        The pipeline's name, and its folder.
    action : str
        ``create`` or ``update``.
    code : str | None
        The code of the pipeline to update.
    version : str
        The version name.

    Returns
    -------
    str
        The line to print.
    """
    try:
        if action == "create":
            code = create_pipeline(name, folder / name, version_name=version)["pipeline"]["code"]
        else:
            upload_pipeline(code, folder / name, version)
    except Exception as e:
        return f"❌ {name}: {e}"
    return f"✅ {name}: {action}d, code {code}"


def main() -> None:
    """Bring the reference workspace to the 20 pipelines of one commit."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("slug", help="the reference workspace")
    parser.add_argument("folder", help="the old code, in a folder named snt_development-<sha>")
    parser.add_argument("--update", action="store_true", help="also update pipelines at another commit")
    parser.add_argument("--dry-run", action="store_true", help="only say what would be done")
    args = parser.parse_args()
    slug = checked_workspace(args.slug)
    folder, version = checked_source(args.folder)
    connect(slug)
    require_access(slug)

    steps = plan(list_pipelines(slug), PIPELINES, version, args.update)
    print(f"{slug}, {version}", flush=True)
    for name, action, code in steps:
        if action == "skip":
            print(f"   {name}: already there")
        elif action == "outdated":
            print(f"⚠️ {name}: there at another version. To update it, run this again with --update")
        elif args.dry_run:
            print(f"   {name}: would {action}")
        else:
            print(push(folder, name, action, code, version), flush=True)
    if args.dry_run:
        print("Dry run: nothing pushed.")
    ready = sum(a == "skip" for _, a, _ in plan(list_pipelines(slug), PIPELINES, version, update=False))
    print(f"\n{ready} of {len(PIPELINES)} pipelines are in {slug} at {version}.")
    sys.exit(0 if ready == len(PIPELINES) or args.dry_run else 1)


if __name__ == "__main__":
    main()
