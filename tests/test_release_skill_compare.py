"""The `release` skill's comparison: what counts as a difference between reference and candidate.

Small files built per test, summarised by workspace_fetch.py and compared by compare_summaries.py.
Nothing is read from OpenHEXA.
"""

import json

from compare_summaries import compare
from workspace_fetch import describe_file

SHAPES = {
    "type": "FeatureCollection",
    "name": "tmp1a2b",
    "features": [
        {
            "type": "Feature",
            "properties": {"ADM2_ID": "a"},
            "geometry": {"type": "Point", "coordinates": [1, 2]},
        },
        {
            "type": "Feature",
            "properties": {"ADM2_ID": "b"},
            "geometry": {"type": "Point", "coordinates": [3, 4]},
        },
    ],
}
OLD_PARAMETERS = {"EXECUTION_TIMESTAMP": "08:00", "N1_METHOD": "PRES", "PULL_SCRIPTS": True}
NEW_PARAMETERS = {
    "EXECUTION_TIMESTAMP": "09:00",
    "N1_METHOD": "PRES",
    "USE_CUSTOM_NOTEBOOKS": False,
    "NOTEBOOK_OVERRIDES": [],
    "SNT_CONFIG_VERSION": "v1",
    "SNT_CONFIG_VERSION_ID": "123",
}


def summary(workspace: str, files: dict[str, bytes]) -> dict:
    """Summarise one dataset holding the given files.

    Returns
    -------
    dict
        A summary shaped like the one workspace_fetch.py writes.
    """
    described = {name: describe_file(name, content) for name, content in files.items()}
    return {
        "workspace": workspace,
        "generated_at": "2026-12-17",
        "datasets": {"snt-x": {"key": "SNT_X", "slug": "snt-x", "present": True, "files": described}},
    }


def run(name: str, reference: bytes, candidate: bytes) -> tuple[int, str]:
    """Compare one file between the two workspaces.

    Returns
    -------
    tuple[int, str]
        The number of problems, and the printed lines.
    """
    lines, problems = compare(summary("ref", {name: reference}), summary("rc", {name: candidate}))
    return problems, "\n".join(lines)


def as_json(value: dict) -> bytes:
    """Encode a dict as a JSON file.

    Returns
    -------
    bytes
        The file's content.
    """
    return json.dumps(value).encode()


def test_same_table_in_another_row_order_passes() -> None:
    """Row order is not a difference."""
    assert run("BFA_x.csv", b"YEAR,CASES\n2023,1\n2024,2\n", b"YEAR,CASES\n2024,2\n2023,1\n")[0] == 0


def test_changed_value_is_a_problem() -> None:
    """Same columns and row count, another value: the case that used to end in PASS."""
    problems, text = run("BFA_x.csv", b"YEAR,CASES\n2023,1\n", b"YEAR,CASES\n2023,9\n")
    assert problems == 1
    assert "FAIL BFA_x.csv" in text
    assert "content differs" in text


def test_missing_column_is_a_problem_and_is_named() -> None:
    """A missing column is reported by name."""
    problems, text = run("BFA_x.csv", b"YEAR,CASES\n2023,1\n", b"YEAR\n2023\n")
    assert problems == 1
    assert "only in A: ['CASES']" in text


def test_shapes_with_another_temporary_name_pass() -> None:
    """The random top-level name is ignored."""
    assert run("BFA_shapes.geojson", as_json(SHAPES), as_json(SHAPES | {"name": "tmp9z8y"}))[0] == 0


def test_moved_shape_is_a_problem() -> None:
    """A changed coordinate is not hidden by ignoring the name."""
    moved = json.loads(json.dumps(SHAPES))
    moved["features"][0]["geometry"]["coordinates"] = [1, 5]
    assert run("BFA_shapes.geojson", as_json(SHAPES), as_json(moved))[0] == 1


def test_parameters_pass_when_only_the_known_settings_differ() -> None:
    """The run time and the settings only one code records are expected."""
    assert run("BFA_parameters.json", as_json(OLD_PARAMETERS), as_json(NEW_PARAMETERS))[0] == 0


def test_another_parameter_value_is_a_problem_and_is_named() -> None:
    """A run with another parameter is not comparable."""
    problems, text = run(
        "BFA_parameters.json", as_json(OLD_PARAMETERS), as_json(NEW_PARAMETERS | {"N1_METHOD": "SUSP-TEST"})
    )
    assert problems == 1
    assert "N1_METHOD" in text


def test_unknown_new_parameter_is_a_problem_and_is_named() -> None:
    """A setting nobody listed as expected is reported."""
    problems, text = run(
        "BFA_parameters.json", as_json(OLD_PARAMETERS), as_json(NEW_PARAMETERS | {"NEW_ONE": 1})
    )
    assert problems == 1
    assert "NEW_ONE" in text


def test_summary_holds_no_parameter_value() -> None:
    """Summaries hold names and hashes only (ADR 0053)."""
    assert "PRES" not in json.dumps(describe_file("BFA_parameters.json", as_json(OLD_PARAMETERS)))


def test_shapes_in_a_summary_of_the_older_script_are_not_passed_silently() -> None:
    """Without a content hash, different bytes stay a problem."""
    old = summary("ref", {"BFA_shapes.geojson": as_json(SHAPES)})
    del old["datasets"]["snt-x"]["files"]["BFA_shapes.geojson"]["content_hash"]
    new = summary("rc", {"BFA_shapes.geojson": as_json(SHAPES | {"name": "tmp9z8y"})})
    assert compare(old, new)[1] == 1


def test_file_in_one_workspace_only_is_a_problem() -> None:
    """A file missing from one side is reported."""
    lines, problems = compare(summary("ref", {"BFA_x.csv": b"YEAR\n2023\n"}), summary("rc", {}))
    assert problems == 1
    assert any("only in A" in line for line in lines)
