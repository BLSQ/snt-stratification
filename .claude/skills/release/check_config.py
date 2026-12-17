"""Check an SNT_config.json before uploading it, for the `release` skill (SKILL.md, step 3.1).

From the repo root:

    python3 .claude/skills/release/check_config.py <config> --lib <snt_lib ref> [--like <live config>]

Runs the validate_config() of that version of snt_lib, the check every SNT pipeline runs first. The
version is the one the workspace's pipelines install: the ref after ``snt_utils.git@`` in their
requirements.txt. It downloads that one file from GitHub; snt_lib itself is not needed.

With ``--like``, it also lists every value that differs from the live config. Renamed dataset keys are
not listed (ADR 0049 changed no slug). Exits with 1 when the config is not valid.
"""

import argparse
import ast
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

import requests

SOURCE_URL = "https://raw.githubusercontent.com/BLSQ/snt_utils/{ref}/snt_lib/snt_pipeline_utils.py"


def validator_from(source: str) -> Callable[[dict], None]:
    """Take validate_config() out of the source of snt_lib's snt_pipeline_utils.py.

    Only that function is run, so that the library's other imports need not be installed.

    Parameters
    ----------
    source : str
        The module's source code.

    Returns
    -------
    Callable[[dict], None]
        The function: it raises when a config is not valid.
    """
    found = [
        n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "validate_config"
    ]
    if not found:
        sys.exit("This version of snt_lib has no validate_config().")
    namespace = {}
    exec(compile(ast.Module(body=found, type_ignores=[]), "validate_config", "exec"), namespace)
    return namespace["validate_config"]


def flatten(value: object, path: str = "") -> dict[str, object]:
    """Give each value of nested dicts its dotted path.

    Parameters
    ----------
    value : object
        The config, or a part of it.
    path : str
        The path of that part.

    Returns
    -------
    dict[str, object]
        The values that are not dicts, by path.
    """
    if not isinstance(value, dict) or not value:
        return {path: value}
    flat = {}
    for key, inner in value.items():
        flat |= flatten(inner, f"{path}.{key}" if path else key)
    return flat


def differences(live: dict, new: dict) -> list[str]:
    """List what differs between the live config and the one to upload.

    Parameters
    ----------
    live : dict
        The country's live config.
    new : dict
        The config to upload.

    Returns
    -------
    list[str]
        One line per value or dataset slug that differs.
    """
    datasets = "SNT_DATASET_IDENTIFIERS"
    a, b = (flatten({k: v for k, v in c.items() if k != datasets}) for c in (live, new))
    lines = []
    for path in sorted(set(a) | set(b)):
        if path not in b:
            lines.append(f"{path}: only in the live file")
        elif path not in a:
            lines.append(f"{path}: only in the new file")
        elif a[path] != b[path]:
            lines.append(f"{path}: {a[path]} in the live file, {b[path]} here")
    slugs_live, slugs_new = (set(c.get(datasets, {}).values()) for c in (live, new))
    lines += [f"dataset slug {s}: only in the live file" for s in sorted(slugs_live - slugs_new)]
    lines += [f"dataset slug {s}: only in the new file" for s in sorted(slugs_new - slugs_live)]
    return lines


def old_indicator_keys(config: dict) -> list[str]:
    """Find the indicator keys ADR 0051 renamed, in a config for this repo's pipelines.

    Parameters
    ----------
    config : dict
        The config to upload.

    Returns
    -------
    list[str]
        The ``*_PREGNANT_WOMAN`` keys; empty for a config with the old dataset keys, where they are right.
    """
    if "SNT_DHIS2_EXTRACTS" not in config.get("SNT_DATASET_IDENTIFIERS", {}):
        return []
    indicators = config.get("DHIS2_DATA_DEFINITIONS", {}).get("DHIS2_INDICATOR_DEFINITIONS", {})
    return sorted(k for k in indicators if re.search(r"_PREGNANT_WOMAN$", k))


def main() -> None:
    """Check the config named on the command line and print the result."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("config")
    parser.add_argument("--lib", required=True, help="snt_lib tag or branch, e.g. v2.1.0")
    parser.add_argument("--like", help="the country's live SNT_config.json, to compare with")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    response = requests.get(SOURCE_URL.format(ref=args.lib), timeout=60)
    if response.status_code == 404:
        sys.exit(f"snt_lib has no version {args.lib}.")
    response.raise_for_status()
    problem = None
    try:
        validator_from(response.text)(config)
    except (KeyError, ValueError) as e:
        problem = str(e)
    print(f"{args.config}, country {config.get('SNT_CONFIG', {}).get('COUNTRY_CODE')}")
    print(f"NOT VALID for snt_lib {args.lib}: {problem}" if problem else f"VALID for snt_lib {args.lib}")
    if old := old_indicator_keys(config):
        problem = problem or "old keys"
        print(f"NOT READY: rename to …_PREGNANT_WOMEN (ADR 0051): {', '.join(old)}")
    if args.like:
        live = json.loads(Path(args.like).read_text(encoding="utf-8"))
        lines = differences(live, config)
        print(f"{len(lines)} difference(s) from the live config" + "".join(f"\n  {line}" for line in lines))
    sys.exit(1 if problem else 0)


if __name__ == "__main__":
    main()
