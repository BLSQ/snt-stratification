"""Wait for pipeline runs to end, then report and compare them, for the `release` skill (SKILL.md, "Waiting").

From the repo root, in the `snt-stratification` conda environment, in the background:

    python3 .claude/skills/release/wait_runs.py <slug>:<run id> [<slug>:<run id>]
    python3 .claude/skills/release/wait_runs.py <reference slug>:<run id> <candidate slug>:<run id> \
        --label 05_iqr --out <snapshots dir>

Prints for each run: status, duration, the warnings and errors (repeats counted once), its last INFO
lines (5, or ``--info N``; 0 for none), the datasets it published and its output files. The last INFO
lines are what SKILL.md 3.5-3.10 give as a run's expected last lines.

With ``--label`` and ``--out``, the reference first, it also:
- names a run that ended in `success` but published no dataset, or wrote no HTML report;
- summarises the datasets the two runs published (workspace_fetch.py) and compares them
  (compare_summaries.py), if both runs succeeded;
- names the candidate's tables without a YEAR column (R21) or with a lowercase column name (R10).

It only reads OpenHEXA: stopping this script never stops a run. Start it again with the same run IDs.
"""

import argparse
import contextlib
import io
import json
import sys
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from compare_summaries import compare
from openhexa.sdk.utils import graphql
from workspace_fetch import checked_out_dir, connect, require_access, summary

QUERY = """
query Run($id: UUID!) {
  pipelineRun(id: $id) {
    status
    duration
    pipeline { code }
    messages { priority message }
    datasetVersions { name dataset { slug } }
    outputs { ... on BucketObject { name } }
  }
}
"""
ENDED = {"success", "failed", "stopped", "terminated", "skipped"}
MAX_FAILED_READS = 30


def fetch_run(slug: str, run_id: str) -> dict:
    """Read one run with the token of its workspace.

    Parameters
    ----------
    slug : str
        The workspace slug.
    run_id : str
        The run's ID.

    Returns
    -------
    dict
        The run's status, duration, pipeline, messages, published dataset versions and outputs.
    """
    connect(slug)
    run = graphql(QUERY, {"id": run_id})["pipelineRun"]
    if run is None:
        require_access(slug)
        raise RuntimeError(f"run {run_id} not found in {slug}")
    return run


def wait_for(
    runs: list[tuple[str, str]], fetch: Callable[[str, str], dict], every: float, max_hours: float
) -> list[dict]:
    """Read the runs again and again until all have ended.

    The first read of each run must work, so that a wrong ID or a refused token stops at once. After
    that, a failed read is retried: a network drop must not end a long wait.

    Parameters
    ----------
    runs : list[tuple[str, str]]
        The workspace slug and the ID of each run.
    fetch : Callable[[str, str], dict]
        Reads one run from its slug and ID.
    every : float
        Seconds between two rounds.
    max_hours : float
        When to stop waiting.

    Returns
    -------
    list[dict]
        The ended runs, in the order asked.
    """
    latest = {}
    for slug, run_id in runs:
        try:
            latest[slug, run_id] = fetch(slug, run_id)
        except Exception as e:
            sys.exit(f"Cannot read run {run_id} in {slug}: {e}")
    deadline = time.time() + max_hours * 3600
    failures = 0
    while pending := [r for r in runs if latest[r]["status"].lower() not in ENDED]:
        if time.time() > deadline:
            sys.exit(
                f"Still running after {max_hours} h: {pending}. The runs go on; start this script again."
            )
        time.sleep(every)
        for run in pending:
            try:
                latest[run] = fetch(*run)
                failures = 0
            except Exception as e:
                failures += 1
                print(f"read failed ({failures}) for {run[1]} in {run[0]}: {e}", flush=True)
                if failures >= MAX_FAILED_READS:
                    sys.exit("Too many failed reads in a row: stopped waiting. The runs are not affected.")
    return [latest[r] for r in runs]


def published(run: dict) -> list[str]:
    """List the datasets a run published a version of.

    Parameters
    ----------
    run : dict
        The run, as read by fetch_run.

    Returns
    -------
    list[str]
        The dataset slugs, sorted.
    """
    return sorted({v["dataset"]["slug"] for v in run["datasetVersions"]})


def run_problems(run: dict) -> list[str]:
    """Say what is wrong with one ended run of an SNT pipeline.

    Parameters
    ----------
    run : dict
        The run, as read by fetch_run.

    Returns
    -------
    list[str]
        One sentence per problem; empty when the run succeeded, published and wrote its report.
    """
    if run["status"].lower() != "success":
        return [f"status is {run['status'].lower()}"]
    problems = []
    if not published(run):
        problems.append("status is success but it published no dataset version")
    if not any((o.get("name") or "").endswith(".html") for o in run["outputs"]):
        problems.append("it wrote no HTML report")
    return problems


def last_info(run: dict, n: int) -> list[str]:
    """Take a run's last INFO messages, where its summary lines are.

    Parameters
    ----------
    run : dict
        The run, as read by fetch_run: its messages in the order they were logged.
    n : int
        How many; none when 0.

    Returns
    -------
    list[str]
        The messages, oldest first, each cut at 400 characters.
    """
    if n <= 0:
        return []
    return [m["message"][:400] for m in run["messages"] if m["priority"] == "INFO"][-n:]


def show_run(slug: str, run_id: str, run: dict, info: int = 5) -> None:
    """Print the short result of one run.

    Parameters
    ----------
    slug : str
        The workspace slug.
    run_id : str
        The run's ID.
    run : dict
        The run, as read by fetch_run.
    info : int
        How many of its last INFO messages to print.
    """
    print(f"\n== {slug} · {run['pipeline']['code']} · {run_id}")
    minutes = round((run["duration"] or 0) / 60, 1)
    print(f"   {run['status'].upper()}, {minutes} min, {len(run['messages'])} messages")
    flagged = Counter(
        (m["priority"], m["message"][:400])
        for m in run["messages"]
        if m["priority"] in {"WARNING", "ERROR", "CRITICAL"}
    )
    for (priority, message), n in flagged.items():
        print(f"   {priority} x{n}: {message}")
    if lines := last_info(run, info):
        print("   last INFO line(s):" + "".join(f"\n     {line}" for line in lines))
    for version in run["datasetVersions"]:
        print(f"   published: {version['dataset']['slug']}, version {version['name']}")
    for output in run["outputs"]:
        print(f"   output: {output.get('name')}")


def column_findings(candidate: dict) -> list[str]:
    """Find the tables without YEAR (R21) or with a column name that is not uppercase (R10).

    Parameters
    ----------
    candidate : dict
        The candidate's summary, as written by workspace_fetch.py.

    Returns
    -------
    list[str]
        One line per finding.
    """
    findings = []
    for slug, dataset in candidate["datasets"].items():
        for name, info in dataset.get("files", {}).items():
            columns = info.get("columns")
            if columns is None:
                continue
            if "YEAR" not in columns:
                findings.append(f"{slug} / {name}: no YEAR column")
            if lower := [c for c in columns if c != c.upper()]:
                findings.append(f"{slug} / {name}: not uppercase: {lower}")
    return findings


def replaced_versions(run: dict, taken: dict) -> list[str]:
    """Find the datasets whose latest version, the one compared, is not the one the run published.

    Parameters
    ----------
    run : dict
        The run, as read by fetch_run.
    taken : dict
        The summary taken after it.

    Returns
    -------
    list[str]
        One line per dataset that another run has replaced.
    """
    last = {v["dataset"]["slug"]: v["name"] for v in run["datasetVersions"]}
    return [
        f"{slug}: the latest version is {found}, but this run published {name}"
        for slug, name in last.items()
        if (found := taken["datasets"][slug].get("version")) != name
    ]


def snapshot(slug: str, label: str, out_dir: Path, datasets: list[str]) -> dict:
    """Summarise some datasets of one workspace, without the line-per-file progress.

    Parameters
    ----------
    slug : str
        The workspace slug.
    label : str
        The step, e.g. ``05_iqr``.
    out_dir : Path
        Where the summary file is written.
    datasets : list[str]
        The dataset slugs.

    Returns
    -------
    dict
        The summary.
    """
    connect(slug)
    with contextlib.redirect_stdout(io.StringIO()):
        summary(slug, label, out_dir, datasets)
    return json.loads((out_dir / f"{slug}__{label}_summary.json").read_text(encoding="utf-8"))


def compare_step(runs: list[tuple[str, str]], results: list[dict], label: str, out_dir: Path) -> None:
    """Check the two runs of one step and compare what they published.

    Parameters
    ----------
    runs : list[tuple[str, str]]
        The reference's slug and run ID, then the candidate's.
    results : list[dict]
        The two ended runs, in the same order.
    label : str
        The step, e.g. ``05_iqr``.
    out_dir : Path
        Where the two summaries are written.
    """
    print(f"\n---- {label}")
    for (slug, _), run in zip(runs, results, strict=True):
        for problem in run_problems(run):
            print(f"CHECK {slug}: {problem}")
    datasets = sorted({s for run in results for s in published(run)})
    if any(run["status"].lower() != "success" for run in results) or not datasets:
        print("NOT COMPARED: a run did not succeed, or nothing was published")
        return
    reference, candidate = (snapshot(slug, label, out_dir, datasets) for slug, _ in runs)
    replaced = [
        f"CHECK {slug}: {line}"
        for (slug, _), run, taken in zip(runs, results, (reference, candidate), strict=True)
        for line in replaced_versions(run, taken)
    ]
    if replaced:
        print("\n".join(replaced) + "\nNOT COMPARED: a later run has replaced what this step published")
        return
    lines, problems = compare(reference, candidate)
    print("A = reference, B = candidate\n" + "\n".join(lines))
    for finding in column_findings(candidate):
        print(f"CHECK candidate: {finding}")
    print(f"\n{'PASS' if problems == 0 else f'FAIL: {problems} problem(s)'}")


def main() -> None:
    """Wait for the runs named on the command line, then print their results."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("runs", nargs="+", help="<workspace slug>:<run id>, the reference first")
    parser.add_argument("--label", help="compare the two runs, under this step name, e.g. 05_iqr")
    parser.add_argument("--out", help="folder for the two summaries, with --label")
    parser.add_argument("--info", type=int, default=5, help="last INFO messages to print per run; 0 for none")
    parser.add_argument("--every", type=float, default=30, help="seconds between checks")
    parser.add_argument("--max-hours", type=float, default=12)
    args = parser.parse_args()
    if bool(args.label) != bool(args.out) or (args.label and len(args.runs) != 2):
        parser.error("to compare, give two runs, --label and --out")
    if not all(":" in r for r in args.runs):
        parser.error("write each run as <workspace slug>:<run id>")
    out_dir = checked_out_dir(args.out) if args.out else None

    runs = [tuple(r.split(":", 1)) for r in args.runs]
    results = wait_for(runs, fetch_run, args.every, args.max_hours)
    for (slug, run_id), run in zip(runs, results, strict=True):
        show_run(slug, run_id, run, args.info)
    if out_dir:
        sys.stdout.flush()
        compare_step(runs, results, args.label, out_dir)


if __name__ == "__main__":
    main()
