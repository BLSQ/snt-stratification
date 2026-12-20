"""Read an OpenHEXA workspace from this machine, for the `release` skill (SKILL.md 3.1, 3.8, 3.11-3.12).

Three commands, run from the repo root in the `snt-stratification` conda environment:

    python3 .claude/skills/release/workspace_fetch.py summary <slug> <label> <out dir> [--only SLUG,...]
    python3 .claude/skills/release/workspace_fetch.py file <slug> <file path> <out dir>
    python3 .claude/skills/release/workspace_fetch.py config <slug> <out dir> --from dataset|files

``summary`` writes ``<out dir>/<workspace slug>__<label>_summary.json``: for every file in the latest
version of each dataset named in the workspace's SNT_config.json (or only the dataset slugs given
with ``--only``), its size, sha256 and a description of its content: for tables (.parquet/.csv) the row
count, columns, dtypes and an order-independent hash; for shapes (.geojson) the number of features and
a hash that ignores the random top-level name; for {CC}_parameters.json each setting's name and the
hash of its value. Datasets are keyed by slug, which ADR 0049 left unchanged, so a
workspace on the old dataset keys compares with one on the new keys. The data is read in memory and
never written: only names, counts and hashes are. Compare two summaries with compare_summaries.py.

A table that holds a name of the rename map, as a column or as a value of its ``INDICATOR`` column, is
also described as the reference would write it: each new name replaced by the old one (ADR 0051), and
hashed whatever its column order. The map is ADR 0051's four indicators (RENAMES); ``--rename NEW=OLD``
adds a pair. ADR 0049 needs none: it renamed dataset keys, and datasets are matched by slug.

``file`` downloads one workspace file, such as ``snt_status/status_latest.json``, into
``<out dir>``. Data files (.csv, .parquet, .xlsx, .rds, .geojson, .tif) are refused.

``config`` writes a workspace's SNT_config.json as ``<out dir>/SNT_config.json``, and refuses to replace
one already there. ``--from dataset`` reads the SNT_CONFIGURATION dataset, where this repo's pipelines
read it (ADR 0043): its latest version, or the one named with ``--version``. ``--from files`` reads
``configuration/SNT_config.json``, where the old pipelines read it. Which one is never guessed: a
workspace on the old pipelines may also hold an SNT_CONFIGURATION dataset they never read.

The token is the one ``openhexa workspaces add <workspace slug>`` saved in ``~/.openhexa.ini``; it is
never printed. ``<out dir>`` must be under the repo's git-ignored ``ignore/`` folder, or outside the
repo.
"""

import argparse
import configparser
import hashlib
import io
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests
from openhexa.sdk import workspace
from openhexa.sdk.utils import graphql

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DATASET = "snt-configuration"
CONFIG_FILE = "SNT_config.json"
DATA_SUFFIXES = {".csv", ".parquet", ".xlsx", ".xls", ".rds", ".geojson", ".tif", ".tiff"}
# ADR 0051 §1: each name this repo's pipelines write, with the name the old pipelines write instead.
RENAMES = {f"{p}_PREGNANT_WOMEN": f"{p}_PREGNANT_WOMAN" for p in ("SUSP", "TEST", "CONF", "PRES")}
# Columns of long tables whose values are indicator names.
VALUE_COLUMNS = ("INDICATOR",)


def connect(slug: str) -> None:
    """Point the OpenHEXA SDK at a workspace, with the token the CLI saved for it.

    Sets ``HEXA_SERVER_URL``, ``HEXA_TOKEN`` and ``HEXA_WORKSPACE`` for this process; the SDK reads
    them when it is called, not when it is imported.

    Parameters
    ----------
    slug : str
        The workspace slug.
    """
    ini = configparser.ConfigParser()
    ini.read(Path.home() / ".openhexa.ini")
    if not ini.has_option("workspaces", slug):
        sys.exit(f"No token for {slug} in ~/.openhexa.ini. Run first: openhexa workspaces add {slug}")
    os.environ["HEXA_SERVER_URL"] = ini["openhexa"]["url"]
    os.environ["HEXA_TOKEN"] = ini["workspaces"][slug]
    os.environ["HEXA_WORKSPACE"] = slug


def require_access(slug: str) -> None:
    """Stop with a clear message when the saved token of a workspace no longer works.

    Asked for a file or a run, OpenHEXA answers a refused token with NOT_FOUND.

    Parameters
    ----------
    slug : str
        The workspace slug, already connected with connect().
    """
    try:
        found = graphql("query W($slug: String!) { workspace(slug: $slug) { slug } }", {"slug": slug})[
            "workspace"
        ]
    except Exception as e:
        if "UNAUTHENTICATED" not in str(e):
            raise
        found = None
    if found is None:
        sys.exit(
            f"The token saved for {slug} is refused. `openhexa workspaces add {slug}` saves a new one. "
            "It also makes this workspace the active one for pushes: never do it for a live workspace."
        )


def checked_out_dir(path: str) -> Path:
    """Refuse an output folder inside the repo but outside ``ignore/``, so nothing lands in git.

    Parameters
    ----------
    path : str
        The output folder given on the command line.

    Returns
    -------
    Path
        The resolved folder, created if missing.
    """
    out = Path(path).resolve()
    if out.is_relative_to(REPO_ROOT) and not out.is_relative_to(REPO_ROOT / "ignore"):
        sys.exit(f"{out} is inside the repo but not under ignore/: pick a folder under ignore/.")
    out.mkdir(parents=True, exist_ok=True)
    return out


def download_object(slug: str, key: str) -> bytes:
    """Download one file of the workspace's bucket.

    Parameters
    ----------
    slug : str
        The workspace slug.
    key : str
        The file's path in the workspace, e.g. ``snt_status/status_latest.json``.

    Returns
    -------
    bytes
        The file's content.
    """
    rsp = graphql(
        """
        mutation($input: PrepareObjectDownloadInput!) {
          prepareObjectDownload(input: $input) { success errors downloadUrl }
        }
        """,
        {"input": {"workspaceSlug": slug, "objectKey": key}},
    )["prepareObjectDownload"]
    if not rsp["success"]:
        sys.exit(f"Cannot download {key} from {slug}: {rsp['errors']}")
    response = requests.get(rsp["downloadUrl"], timeout=600)
    response.raise_for_status()
    return response.content


def load_config(slug: str) -> tuple[dict, str]:
    """Read the workspace's SNT_config.json from where its pipelines read it.

    The latest version of the SNT_CONFIGURATION dataset when the workspace has one with a version
    (ADR 0043); otherwise ``configuration/SNT_config.json``, as in a workspace on the old repo.

    Parameters
    ----------
    slug : str
        The workspace slug.

    Returns
    -------
    tuple[dict, str]
        The config, and a description of where it was read from.
    """
    try:
        dataset = workspace.get_dataset(CONFIG_DATASET)
    except Exception:  # the SDK raises when the dataset does not exist
        dataset = None
    version = dataset.latest_version if dataset is not None else None
    if version is None:
        key = f"configuration/{CONFIG_FILE}"
        return json.loads(download_object(slug, key)), key
    # A dataset with a version is what the pipelines read: no fallback to disk from here on.
    config_file = version.get_file(CONFIG_FILE)
    if config_file is None:
        sys.exit(f"{CONFIG_FILE} is not in version {version.name} of {CONFIG_DATASET}")
    response = requests.get(config_file.download_url, timeout=600)
    response.raise_for_status()
    return response.json(), f"dataset {CONFIG_DATASET}, version {version.name}"


def config_from_dataset(version_name: str | None) -> tuple[bytes, str]:
    """Download SNT_config.json from a version of the connected workspace's SNT_CONFIGURATION dataset.

    Parameters
    ----------
    version_name : str | None
        The version's name; the latest version when None.

    Returns
    -------
    tuple[bytes, str]
        The file's content, and where it was read from: dataset, version name and version id.
    """
    try:
        dataset = workspace.get_dataset(CONFIG_DATASET)
    except Exception:  # the SDK raises when the dataset does not exist
        sys.exit(
            f"No {CONFIG_DATASET} dataset in this workspace. On the old pipelines? Then use --from files."
        )
    if version_name is None:
        version = dataset.latest_version
        if version is None:
            sys.exit(f"{CONFIG_DATASET} has no version yet.")
    else:
        version = next((v for v in dataset.versions if v.name == version_name), None)
        if version is None:
            sys.exit(f"{CONFIG_DATASET} has no version named {version_name}.")
    config_file = version.get_file(CONFIG_FILE)
    if config_file is None:
        sys.exit(f"{CONFIG_FILE} is not in version {version.name} of {CONFIG_DATASET}.")
    response = requests.get(config_file.download_url, timeout=600)
    response.raise_for_status()
    return response.content, f"dataset {CONFIG_DATASET}, version {version.name}, id {version.id}"


def save_config(slug: str, source: str, version_name: str | None, out_dir: Path) -> Path:
    """Write the workspace's SNT_config.json as ``<out dir>/SNT_config.json``, never over an existing one.

    Parameters
    ----------
    slug : str
        The workspace slug, already connected with connect().
    source : str
        ``dataset`` (SNT_CONFIGURATION, this repo's pipelines) or ``files`` (``configuration/``, the
        old pipelines).
    version_name : str | None
        With ``dataset``, the version to read; the latest when None. Refused with ``files``.
    out_dir : Path
        The folder to write into.

    Returns
    -------
    Path
        The file written.
    """
    target = out_dir / CONFIG_FILE
    if target.exists():
        sys.exit(f"{target} exists already: not replaced. Move it away first if it is to be fetched again.")
    if source == "dataset":
        content, origin = config_from_dataset(version_name)
    elif version_name is not None:
        sys.exit("--version names a dataset version: it needs --from dataset.")
    else:
        key = f"configuration/{CONFIG_FILE}"
        content, origin = download_object(slug, key), f"Files, {key}"
    try:
        json.loads(content)
    except ValueError:
        sys.exit(f"What {origin} holds is not JSON: not written.")
    target.write_bytes(content)
    print(f"Config of {slug} read from {origin}, {len(content)} bytes")
    print(f"Written: {target}")
    return target


def content_hash(df: pd.DataFrame) -> str:
    """Hash a table's values, whatever the order of its rows.

    Parameters
    ----------
    df : pd.DataFrame
        The table.

    Returns
    -------
    str
        The sha256 of the sorted row hashes; values are compared as text.
    """
    row_hashes = pd.util.hash_pandas_object(df.astype(str), index=False).sort_values().to_numpy()
    return hashlib.sha256(row_hashes.tobytes()).hexdigest()


def renamed_summary(df: pd.DataFrame, renames: dict[str, str]) -> dict | None:
    """Describe a table as the reference would write it, if it holds a name of the rename map.

    Parameters
    ----------
    df : pd.DataFrame
        The table.
    renames : dict[str, str]
        Each new name, with the old name it replaces.

    Returns
    -------
    dict | None
        ``columns`` and ``dtypes`` after renaming, ``content_hash`` with the columns sorted by name, so
        that their order does not matter, and what was renamed: ``renamed_columns`` and the number of
        ``renamed_values``. None when the table holds none of the names, old or new.
    """
    names = set(renames) | set(renames.values())
    value_columns = [c for c in VALUE_COLUMNS if c in df.columns]
    if not names & set(df.columns) and not any(df[c].isin(names).any() for c in value_columns):
        return None
    renamed = df.rename(columns=renames)
    renamed_values = 0
    for c in value_columns:
        renamed_values += int(df[c].isin(list(renames)).sum())
        renamed[c] = df[c].replace(renames)
    return {
        "columns": list(renamed.columns),
        "dtypes": {c: str(t) for c, t in renamed.dtypes.items()},
        "content_hash": content_hash(renamed[sorted(renamed.columns)]),
        "renamed_columns": sorted(c for c in df.columns if c in renames),
        "renamed_values": renamed_values,
    }


def table_summary(content: bytes, suffix: str, renames: dict[str, str] = RENAMES) -> dict:
    """Describe a table by its shape and an order-independent hash of its content.

    Parameters
    ----------
    content : bytes
        The file's content.
    suffix : str
        ``.parquet`` or ``.csv``.
    renames : dict[str, str]
        The rename map, for renamed_summary.

    Returns
    -------
    dict
        ``rows``, ``columns``, ``dtypes`` and ``content_hash`` (row order does not matter), plus
        ``renamed`` when renamed_summary gives one.
    """
    if suffix == ".parquet":
        df = pd.read_parquet(io.BytesIO(content))
    else:
        df = pd.read_csv(io.BytesIO(content), low_memory=False)
    info = {
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "content_hash": content_hash(df),
    }
    if (renamed := renamed_summary(df, renames)) is not None:
        info["renamed"] = renamed
    return info


def hash_json(value: object) -> str:
    """Hash a JSON value, whatever the order of its keys.

    Parameters
    ----------
    value : object
        A value read from a JSON file.

    Returns
    -------
    str
        The sha256 of its canonical form.
    """
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def describe_content(filename: str, content: bytes, renames: dict[str, str] = RENAMES) -> dict:
    """Describe what a table, a shapes file or a parameter file holds, for compare_summaries.py.

    Parameters
    ----------
    filename : str
        The file's name in the dataset.
    content : bytes
        The file's content.
    renames : dict[str, str]
        The rename map, for tables.

    Returns
    -------
    dict
        Counts, names and hashes; empty for any other kind of file.
    """
    suffix = Path(filename).suffix.lower()
    if suffix in {".parquet", ".csv"}:
        return table_summary(content, suffix, renames)
    if suffix == ".geojson":
        # The top-level "name" is the temporary file the shapes were written through: random.
        shapes = {k: v for k, v in json.loads(content).items() if k != "name"}
        return {"features": len(shapes["features"]), "content_hash": hash_json(shapes)}
    if filename.endswith("_parameters.json"):
        return {"parameters": {k: hash_json(v) for k, v in json.loads(content).items()}}
    return {}


def describe_file(filename: str, content: bytes, renames: dict[str, str] = RENAMES) -> dict:
    """Describe one dataset file by its size, hashes and structure, never by its values.

    Parameters
    ----------
    filename : str
        The file's name in the dataset.
    content : bytes
        The file's content.
    renames : dict[str, str]
        The rename map, for tables.

    Returns
    -------
    dict
        ``bytes`` and ``sha256``, plus the description from describe_content, or ``read_error`` when the
        file cannot be read.
    """
    info = {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
    try:
        info |= describe_content(filename, content, renames)
    except Exception as e:
        info["read_error"] = str(e)
    return info


def summary(
    slug: str, label: str, out_dir: Path, only: list[str] | None, renames: dict[str, str] = RENAMES
) -> None:
    """Write the summary of the workspace's SNT datasets.

    Prints one line per file as it goes: a summary downloads every file, and the DHIS2 extracts are
    large.

    Parameters
    ----------
    slug : str
        The workspace slug.
    label : str
        A name for this snapshot, e.g. ``final`` or ``after-outliers-iqr``.
    out_dir : Path
        Where to write ``<slug>__<label>_summary.json``.
    only : list[str] | None
        Dataset slugs to summarise; all those in the config when None.
    renames : dict[str, str]
        The rename map, for tables; written into the summary.
    """
    config, config_source = load_config(slug)
    print(f"Config read from {config_source}", flush=True)
    keys = {s: k for k, s in config["SNT_DATASET_IDENTIFIERS"].items()}
    result = {
        "workspace": slug,
        "label": label,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "config_source": config_source,
        "renames": renames,
        "datasets": {},
    }
    for ds_slug in only or sorted(keys):
        entry = {"key": keys.get(ds_slug), "slug": ds_slug, "present": False}
        try:
            dataset = workspace.get_dataset(ds_slug)
        except Exception as e:
            dataset = None
            reason = "not in this workspace" if "does not exist" in str(e) else f"not readable ({e})"
            print(f"{ds_slug}: {reason}", flush=True)
        version = dataset.latest_version if dataset is not None else None
        if version is not None:
            files = {}
            for f in version.files:
                print(f"  {ds_slug} / {f.filename} …", flush=True)
                response = requests.get(f.download_url, timeout=600)
                response.raise_for_status()
                files[f.filename] = describe_file(f.filename, response.content, renames)
            entry |= {
                "present": True,
                "version": version.name,
                "version_created_at": str(version.created_at),
                "files": files,
            }
            print(f"{ds_slug}: version {version.name}, {len(files)} file(s)", flush=True)
        result["datasets"][ds_slug] = entry
    out = out_dir / f"{slug}__{label}_summary.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Written: {out}")


def main() -> None:
    """Parse the command line and run ``summary`` or ``file``; exit with a message on a wrong argument."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("summary", help="summarise the workspace's SNT datasets")
    s.add_argument("slug")
    s.add_argument("label")
    s.add_argument("out_dir")
    s.add_argument("--only", help="comma-separated dataset slugs")
    s.add_argument("--rename", action="append", default=[], help="NEW=OLD, added to ADR 0051's renames")
    f = sub.add_parser("file", help="download one workspace file")
    f.add_argument("slug")
    f.add_argument("path")
    f.add_argument("out_dir")
    c = sub.add_parser("config", help="download the workspace's SNT_config.json")
    c.add_argument("slug")
    c.add_argument("out_dir")
    c.add_argument("--from", dest="source", required=True, choices=["dataset", "files"])
    c.add_argument("--version", help="the SNT_CONFIGURATION version's name; the latest when omitted")
    args = parser.parse_args()

    out_dir = checked_out_dir(args.out_dir)
    connect(args.slug)
    require_access(args.slug)
    if args.command == "summary":
        if bad := [r for r in args.rename if r.count("=") != 1]:
            sys.exit(f"Write each --rename as NEW=OLD: {bad}")
        renames = RENAMES | dict(r.split("=") for r in args.rename)
        summary(args.slug, args.label, out_dir, args.only.split(",") if args.only else None, renames)
    elif args.command == "config":
        save_config(args.slug, args.source, args.version, out_dir)
    else:
        if Path(args.path).suffix.lower() in DATA_SUFFIXES:
            sys.exit(f"{args.path} is a data file: refused, so no country data lands on disk.")
        target = out_dir / f"{args.slug}__{Path(args.path).name}"
        target.write_bytes(download_object(args.slug, args.path))
        print(f"Written: {target}")


if __name__ == "__main__":
    main()
