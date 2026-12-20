"""Check an SNT_config.json before uploading it, for the `release` skill (SKILL.md, step 3.1).

From the repo root:

    python3 .claude/skills/release/check_config.py <config> --lib <snt_lib ref> [--like <other config>]

Runs the validate_config() of that version of snt_lib, the check every SNT pipeline runs first. The
version is the one the workspace's pipelines install: the ref after ``snt_utils.git@`` in their
requirements.txt. It downloads that one file from GitHub; snt_lib itself is not needed.

With ``--like``, it also lists every value that differs from another config: the live one when checking
the reference's, the reference's when checking the candidate's (SKILL.md 3.1). Renamed dataset keys are
not listed (ADR 0049 changed no slug). Exits with 1 when the config is not valid, or when a config for
this repo's pipelines still has one of the four indicator keys ADR 0051 renamed.
"""

import argparse
import ast
import json
import sys
from collections.abc import Callable
from pathlib import Path

import requests

SOURCE_URL = "https://raw.githubusercontent.com/BLSQ/snt_utils/{ref}/snt_lib/snt_pipeline_utils.py"

# ADR 0051 §1: the only keys renamed to …_PREGNANT_WOMEN. Country keys stay singular (§5).
RENAMED_BY_ADR_0051 = tuple(f"{p}_PREGNANT_WOMAN" for p in ("SUSP", "TEST", "CONF", "PRES"))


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


def differences(like: dict, new: dict) -> list[str]:
    """List what differs between the config compared with (``--like``) and the one to upload.

    Parameters
    ----------
    like : dict
        The config compared with: the live one, or the reference's.
    new : dict
        The config to upload.

    Returns
    -------
    list[str]
        One line per value or dataset slug that differs.
    """
    datasets = "SNT_DATASET_IDENTIFIERS"
    a, b = (flatten({k: v for k, v in c.items() if k != datasets}) for c in (like, new))
    lines = []
    for path in sorted(set(a) | set(b)):
        if path not in b:
            lines.append(f"{path}: only in the compared file")
        elif path not in a:
            lines.append(f"{path}: only in this file")
        elif a[path] != b[path]:
            lines.append(f"{path}: {a[path]} in the compared file, {b[path]} here")
    slugs_like, slugs_new = (set(c.get(datasets, {}).values()) for c in (like, new))
    lines += [f"dataset slug {s}: only in the compared file" for s in sorted(slugs_like - slugs_new)]
    lines += [f"dataset slug {s}: only in this file" for s in sorted(slugs_new - slugs_like)]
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
        The four keys of ADR 0051 §1 still spelled ``…_PREGNANT_WOMAN``; empty for a config with the old
        dataset keys, where they are right. Country keys such as Niger's ``MALADM_PREGNANT_WOMAN`` are
        left out: ADR 0051 §5 does not rename them.
    """
    if "SNT_DHIS2_EXTRACTS" not in config.get("SNT_DATASET_IDENTIFIERS", {}):
        return []
    indicators = config.get("DHIS2_DATA_DEFINITIONS", {}).get("DHIS2_INDICATOR_DEFINITIONS", {})
    return sorted(k for k in indicators if k in RENAMED_BY_ADR_0051)


def main() -> None:
    """Check the config named on the command line and print the result."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("config")
    parser.add_argument("--lib", required=True, help="snt_lib tag or branch, e.g. v2.1.0")
    parser.add_argument("--like", help="another SNT_config.json to compare: the live one, or the reference's")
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
        like = json.loads(Path(args.like).read_text(encoding="utf-8"))
        lines = differences(like, config)
        print(f"{len(lines)} difference(s) from {args.like}" + "".join(f"\n  {line}" for line in lines))
    sys.exit(1 if problem else 0)


if __name__ == "__main__":
    main()
