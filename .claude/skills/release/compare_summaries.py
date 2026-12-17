"""Compare two dataset summaries written by workspace_fetch.py.

Usage (from the repo root; A = the reference workspace, B = the candidate):
    python3 .claude/skills/release/compare_summaries.py A_summary.json B_summary.json

Datasets are matched by slug, not by config key: ADR 0049 renamed 11 keys but no slug, so a
reference on the old keys compares with a candidate on the new ones. PASS = every dataset present
in both, the same file names, and no difference in any file: for a table, the same columns (names
and order), types, row count and values, row order ignored.

Two kinds of file never have the same bytes, so only what matters in them is compared:
- shapes (.geojson): everything but the top-level "name", a random temporary file name;
- {CC}_parameters.json: everything but the run time and the settings that only one of the two codes
  records (EXPECTED_ONLY_IN). Those settings are listed on the line.

A FAIL line is a difference to explain, not yet a failed verification: the `release` skill (SKILL.md,
step 3.12) says how.
"""

import json
import sys
from pathlib import Path

RUN_TIME = "EXECUTION_TIMESTAMP"
# Settings recorded by only one of the two codes: A = snt_development, B = this repo (ADR 0043, 0044, 0046).
EXPECTED_ONLY_IN = {
    "A": {"PULL_SCRIPTS"},
    "B": {"NOTEBOOK_OVERRIDES", "SNT_CONFIG_VERSION", "SNT_CONFIG_VERSION_ID", "USE_CUSTOM_NOTEBOOKS"},
}


def by_slug(summary: dict) -> dict:
    """Index a summary's datasets by slug, whatever they are keyed by in the file.

    Parameters
    ----------
    summary : dict
        A summary as written by workspace_fetch.py (keyed by slug) or by the older
        dataset_summary.py (keyed by config key, with the slug inside each entry).

    Returns
    -------
    dict
        The dataset entries, keyed by slug.
    """
    return {entry.get("slug") or key: entry for key, entry in summary["datasets"].items()}


def compare_tables(x: dict, y: dict) -> tuple[bool, str, list[str]]:
    """Compare two tables by columns, types, row count and values.

    Parameters
    ----------
    x, y : dict
        The file's entry in summary A and in summary B.

    Returns
    -------
    tuple[bool, str, list[str]]
        Whether they are the same, the description, and detail lines.
    """
    same_cols = x.get("columns") == y.get("columns")
    same_types = x.get("dtypes") == y.get("dtypes")
    same_content = x.get("content_hash") == y.get("content_hash")
    details = []
    if not same_cols:
        details = [
            f"only in A: {sorted(set(x.get('columns', [])) - set(y.get('columns', [])))}",
            f"only in B: {sorted(set(y.get('columns', [])) - set(x.get('columns', [])))}",
        ]
    text = (
        f"rows {x.get('rows')} / {y.get('rows')}, columns {'same' if same_cols else 'DIFFER'}, "
        f"dtypes {'same' if same_types else 'differ'}, content {'identical' if same_content else 'differs'}"
    )
    return same_cols and same_types and same_content and x.get("rows") == y.get("rows"), text, details


def compare_parameters(x: dict, y: dict) -> tuple[bool, str, list[str]]:
    """Compare two parameter files, leaving out the run time and the settings only one code records.

    Parameters
    ----------
    x, y : dict
        The ``parameters`` of the file in summary A and in summary B: each name with the hash of its
        value.

    Returns
    -------
    tuple[bool, str, list[str]]
        Whether they are the same, the description, and detail lines.
    """
    only = {"A": set(x) - set(y), "B": set(y) - set(x)}
    unexpected = {side: sorted(names - EXPECTED_ONLY_IN[side]) for side, names in only.items()}
    changed = sorted(k for k in set(x) & set(y) if x[k] != y[k] and k != RUN_TIME)
    details = [f"different value: {changed}"] if changed else []
    details += [f"only in {side}: {names}" for side, names in unexpected.items() if names]
    known = [
        f"only in {side}, expected: {', '.join(sorted(names & EXPECTED_ONLY_IN[side]))}"
        for side, names in only.items()
        if names & EXPECTED_ONLY_IN[side]
    ]
    text = "; ".join([f"settings {'DIFFER' if details else 'same'}, run time ignored", *known])
    return not details, text, details


def compare_files(x: dict, y: dict) -> tuple[bool, str, list[str]]:
    """Compare one file of a dataset between the two summaries.

    Parameters
    ----------
    x, y : dict
        The file's entry in summary A and in summary B.

    Returns
    -------
    tuple[bool, str, list[str]]
        Whether they are the same, the description, and detail lines.
    """
    if "rows" in x or "rows" in y:
        return compare_tables(x, y)
    if x["sha256"] == y["sha256"]:
        return True, "identical", []
    if "parameters" in x and "parameters" in y:
        return compare_parameters(x["parameters"], y["parameters"])
    if "content_hash" in x and "content_hash" in y:
        same = x["content_hash"] == y["content_hash"]
        text = f"features {x['features']} / {y['features']}, content {'identical' if same else 'differs'}"
        return same, f"{text}, top-level name ignored", []
    return False, f"bytes {x['bytes']} / {y['bytes']}, differs; its content was not compared", []


def compare(a: dict, b: dict) -> tuple[list[str], int]:
    """Compare every dataset of two summaries.

    Parameters
    ----------
    a : dict
        The reference's summary.
    b : dict
        The candidate's summary.

    Returns
    -------
    tuple[list[str], int]
        The lines to print, and the number of problems.
    """
    sa, sb = by_slug(a), by_slug(b)
    lines, problems = [], 0
    for slug in sorted(set(sa) | set(sb)):
        da, db = sa.get(slug, {}), sb.get(slug, {})
        if not da.get("present") and not db.get("present"):
            continue
        keys = {da.get("key"), db.get("key")} - {None}
        lines.append(f"== {slug} (key {' / '.join(sorted(keys)) or '?'})")
        if not (da.get("present") and db.get("present")):
            lines.append(f"   FAIL present in A: {bool(da.get('present'))}, in B: {bool(db.get('present'))}")
            problems += 1
            continue
        fa, fb = da["files"], db["files"]
        for name in sorted(set(fa) | set(fb)):
            if name not in fa or name not in fb:
                lines.append(f"   FAIL {name}: only in {'A' if name in fa else 'B'}")
                problems += 1
                continue
            same, text, details = compare_files(fa[name], fb[name])
            problems += not same
            lines.append(f"   {'ok  ' if same else 'FAIL'} {name}: {text}")
            lines += [f"        {d}" for d in details]
    return lines, problems


def main() -> None:
    """Compare the two summaries named on the command line and print the result."""
    if len(sys.argv) != 3:
        sys.exit("Usage: compare_summaries.py A_summary.json B_summary.json (A = reference, B = candidate)")
    a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:3])
    lines, problems = compare(a, b)
    print(f"A = {a['workspace']} ({a['generated_at']})\nB = {b['workspace']} ({b['generated_at']})\n")
    print("\n".join(lines))
    print(f"\n{'PASS' if problems == 0 else f'FAIL: {problems} problem(s)'}")


if __name__ == "__main__":
    main()
