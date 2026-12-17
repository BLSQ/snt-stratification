"""Wait until uploaded files are in every workspace, for the `release` skill (SKILL.md, "Waiting").

From the repo root, in the `snt-stratification` conda environment, in the background:

    python3 .claude/skills/release/wait_files.py <folder> <file name>[:<bytes>] [...] --in <slug> [<slug>]

For example, with the size given after the name when it is known:

    python3 .claude/skills/release/wait_files.py data/dhs/raw BFBR81SV.ZIP BFHR81SV.ZIP:123456 --in <slug>

Ends when each file is in each workspace under that exact name, with the given size or, without one,
the same size everywhere. It only reads names and sizes.
"""

import argparse
import sys
import time

from openhexa.sdk.utils import graphql
from workspace_fetch import connect

QUERY = """
query File($slug: String!, $key: String!) {
  workspace(slug: $slug) { bucket { object(key: $key) { size } } }
}
"""


def file_sizes(slug: str, folder: str, names: list[str]) -> dict[str, int | None]:
    """Read the size of some files of one workspace.

    Parameters
    ----------
    slug : str
        The workspace slug.
    folder : str
        The folder that holds the files, e.g. ``data/dhs/raw``.
    names : list[str]
        The file names.

    Returns
    -------
    dict[str, int | None]
        The size in bytes per name, None when the file is not there.
    """
    connect(slug)
    sizes = {}
    for name in names:
        workspace = graphql(QUERY, {"slug": slug, "key": f"{folder.strip('/')}/{name}"})["workspace"]
        if workspace is None:
            sys.exit(f"Workspace {slug} not found with the saved token.")
        found = workspace["bucket"]["object"]
        sizes[name] = found["size"] if found else None
    return sizes


def missing_files(states: dict[str, dict[str, int | None]], wanted: dict[str, int | None]) -> list[str]:
    """Say what is still missing or wrong.

    Parameters
    ----------
    states : dict[str, dict[str, int | None]]
        Per workspace slug, the size of each file, None when it is not there.
    wanted : dict[str, int | None]
        The file names, with the expected size or None.

    Returns
    -------
    list[str]
        One line per problem; empty when every file is in place.
    """
    lines = []
    for name, expected in wanted.items():
        sizes = {slug: state[name] for slug, state in states.items()}
        absent = [slug for slug, size in sizes.items() if size is None]
        lines += [f"{slug}: {name} is not there yet" for slug in absent]
        if expected is not None:
            lines += [
                f"{slug}: {name} has {size} bytes, expected {expected}"
                for slug, size in sizes.items()
                if size not in {None, expected}
            ]
        elif not absent and len(set(sizes.values())) > 1:
            listed = ", ".join(f"{slug} {size}" for slug, size in sizes.items())
            lines.append(f"{name} has a different size in each workspace: {listed}")
    return lines


def main() -> None:
    """Check the workspaces every minute until nothing is missing; print each change."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folder")
    parser.add_argument("files", nargs="+", help="<file name>[:<bytes>]")
    parser.add_argument("--in", dest="slugs", nargs="+", required=True, help="workspace slugs")
    parser.add_argument("--every", type=float, default=60, help="seconds between checks")
    parser.add_argument("--max-hours", type=float, default=24)
    args = parser.parse_args()
    wanted = {}
    for item in args.files:
        name, _, size = item.partition(":")
        wanted[name] = int(size) if size else None

    deadline = time.time() + args.max_hours * 3600
    last = None
    while True:
        try:
            missing = missing_files({s: file_sizes(s, args.folder, list(wanted)) for s in args.slugs}, wanted)
        except Exception as e:
            if last is None:  # a refused token must not look like a long wait
                sys.exit(f"Cannot read the workspaces: {e}")
            missing = [f"read failed: {e}"]  # a network drop must not end a long wait
        if not missing:
            print(f"All {len(wanted)} file(s) are in {args.folder} of {' and '.join(args.slugs)}.")
            return
        if missing != last:
            print(time.strftime("%H:%M"), *missing, sep="\n  ", flush=True)
            last = missing
        if time.time() > deadline:
            sys.exit(f"Still missing after {args.max_hours} h.")
        time.sleep(args.every)


if __name__ == "__main__":
    main()
