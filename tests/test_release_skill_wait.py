"""The `release` skill's waiting scripts: when they stop waiting, and what they report.

OpenHEXA is replaced by plain dicts shaped like its answers; nothing is read from it.
"""

import pytest
from wait_files import missing_files
from wait_runs import column_findings, last_info, replaced_versions, run_problems, show_run, wait_for


def ended(status: str = "success", datasets: tuple = ("snt-x",), outputs: tuple = ("report.html",)) -> dict:
    """Build the answer OpenHEXA gives for one run.

    Returns
    -------
    dict
        The run, with the fields run_problems reads.
    """
    return {
        "status": status,
        "datasetVersions": [{"dataset": {"slug": s}} for s in datasets],
        "outputs": [{"name": o} for o in outputs],
    }


def test_run_that_published_and_reported_has_no_problem() -> None:
    """A normal run raises nothing."""
    assert run_problems(ended()) == []


def test_success_that_published_nothing_is_a_problem() -> None:
    """The WorldPop case: status success, no dataset version."""
    assert any("published no dataset" in p for p in run_problems(ended(datasets=())))


def test_missing_html_report_is_a_problem() -> None:
    """The run's data is there but its report is not."""
    assert any("no HTML report" in p for p in run_problems(ended(outputs=())))


def test_failed_run_reports_only_its_status() -> None:
    """A failed run has no output: saying so twice more is noise."""
    assert run_problems(ended("failed", (), ())) == ["status is failed"]


def test_waits_until_both_runs_have_ended_and_keeps_their_order() -> None:
    """The second run ends first; the results still come as asked."""
    answers = {"a": ["running", "running", "success"], "b": ["running", "success"]}

    def fetch(slug: str, run_id: str) -> dict:
        return {"status": answers[slug].pop(0), "id": run_id}

    runs = wait_for([("a", "1"), ("b", "2")], fetch, every=0, max_hours=1)
    assert [r["id"] for r in runs] == ["1", "2"]


def test_a_network_drop_does_not_end_the_wait() -> None:
    """One failed read after a good one is retried."""
    answers = iter(["running", ConnectionError("drop"), "success"])

    def fetch(slug: str, run_id: str) -> dict:
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return {"status": answer}

    assert wait_for([("a", "1")], fetch, every=0, max_hours=1) == [{"status": "success"}]


def test_a_first_read_that_fails_stops_at_once() -> None:
    """A wrong run id or a refused token must not look like a long wait."""

    def fetch(slug: str, run_id: str) -> dict:
        raise RuntimeError(f"run {run_id} not found in {slug}")

    with pytest.raises(SystemExit, match="not found in a"):
        wait_for([("a", "1")], fetch, every=0, max_hours=1)


def test_columns_without_year_or_in_lowercase_are_named() -> None:
    """Rules R21 and R10, on the tables only."""
    files = {
        "ok.csv": {"columns": ["YEAR", "CASES"]},
        "bad.csv": {"columns": ["ADM2", "cases"]},
        "shapes.geojson": {"features": 1},
    }
    findings = column_findings({"datasets": {"snt-x": {"files": files}}})
    assert findings == ["snt-x / bad.csv: no YEAR column", "snt-x / bad.csv: not uppercase: ['cases']"]


def test_a_dataset_replaced_since_the_run_is_named() -> None:
    """The comparison reads the latest version: it must be the one this run published."""
    run = {"datasetVersions": [{"name": "v1", "dataset": {"slug": "snt-x"}}]}
    assert replaced_versions(run, {"datasets": {"snt-x": {"version": "v1"}}}) == []
    findings = replaced_versions(run, {"datasets": {"snt-x": {"version": "v2"}}})
    assert findings == ["snt-x: the latest version is v2, but this run published v1"]


def test_files_missing_in_one_workspace_are_named() -> None:
    """Present in both with the same size = nothing left to wait for."""
    states = {"ref": {"a.tif": 10, "b.tif": 5}, "rc": {"a.tif": 10, "b.tif": None}}
    assert missing_files(states, {"a.tif": None, "b.tif": None}) == ["rc: b.tif is not there yet"]


def test_files_of_another_size_are_not_accepted() -> None:
    """A truncated or wrong file is caught, with or without a known size."""
    states = {"ref": {"a.tif": 10}, "rc": {"a.tif": 7}}
    assert missing_files(states, {"a.tif": 10}) == ["rc: a.tif has 7 bytes, expected 10"]
    assert missing_files(states, {"a.tif": None}) == [
        "a.tif has a different size in each workspace: ref 10, rc 7"
    ]


def messages(*pairs: tuple[str, str]) -> dict:
    """Build a run with these (priority, message) pairs, in the order OpenHEXA logged them.

    Returns
    -------
    dict
        The run, with the fields show_run reads.
    """
    return {
        "status": "success",
        "duration": 60,
        "pipeline": {"code": "snt-workspace-deployer"},
        "messages": [{"priority": p, "message": m} for p, m in pairs],
        "datasetVersions": [],
        "outputs": [],
    }


def test_last_info_lines_are_the_latest_in_order() -> None:
    """A deployer's expected last lines (SKILL.md 3.5-3.7) are its last INFO messages."""
    run = messages(
        ("INFO", "start"),
        ("INFO", "Pipelines: 26/26 deployed."),
        ("WARNING", "pre-release"),
        ("DEBUG", "detail"),
        ("INFO", "Webapps: 2/2 installed or up to date."),
        ("INFO", "Wrote release marker: .snt_release"),
    )
    assert last_info(run, 3) == [
        "Pipelines: 26/26 deployed.",
        "Webapps: 2/2 installed or up to date.",
        "Wrote release marker: .snt_release",
    ]
    assert last_info(run, 0) == []
    assert last_info(messages(("WARNING", "only")), 5) == []


def test_show_run_prints_the_last_info_lines_after_the_warnings(capsys: pytest.CaptureFixture) -> None:
    """The INFO lines come under their own heading, so they are not read as warnings."""
    run = messages(("INFO", "first"), ("WARNING", "careful"), ("INFO", "last"))
    show_run("snt-x", "r1", run, info=1)
    out = capsys.readouterr().out
    assert "WARNING x1: careful" in out
    assert "last INFO line(s):\n     last" in out
    assert "first" not in out
    show_run("snt-x", "r1", run, info=0)
    assert "INFO" not in capsys.readouterr().out
