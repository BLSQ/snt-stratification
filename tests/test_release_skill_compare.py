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


# ADR 0051: the reference writes the old names, the candidate the new ones.
WIDE_OLD = b"YEAR,ADM2_ID,CONF,CONF_PREGNANT_WOMAN,PRES_PREGNANT_WOMAN\n2023,a,5,1,2\n2024,b,6,3,4\n"
WIDE_NEW = b"YEAR,ADM2_ID,CONF,CONF_PREGNANT_WOMEN,PRES_PREGNANT_WOMEN\n2024,b,6,3,4\n2023,a,5,1,2\n"
LONG_OLD = b"YEAR,ADM2_ID,INDICATOR,VALUE\n2023,a,CONF,5\n2023,a,CONF_PREGNANT_WOMAN,1\n"
LONG_NEW = b"YEAR,ADM2_ID,INDICATOR,VALUE\n2023,a,CONF,5\n2023,a,CONF_PREGNANT_WOMEN,1\n"


def test_columns_renamed_by_adr_0051_pass_once_renamed_back() -> None:
    """Niger's routine table: only the four columns' names differ."""
    problems, text = run("NER_routine.csv", WIDE_OLD, WIDE_NEW)
    assert problems == 0, text
    assert "after renaming B back (2 column(s), 0 INDICATOR value(s))" in text
    assert "content identical" in text
    assert "only in A" not in text


def test_a_column_still_missing_after_renaming_is_named() -> None:
    """Renaming back explains four names, not a fifth column that is gone."""
    fewer = b"YEAR,ADM2_ID,CONF_PREGNANT_WOMEN,PRES_PREGNANT_WOMEN\n2024,b,3,4\n2023,a,1,2\n"
    problems, text = run("NER_routine.csv", WIDE_OLD, fewer)
    assert problems == 1
    assert "after renaming, only in A: ['CONF']" in text


def test_renamed_columns_with_another_value_are_a_problem() -> None:
    """Renaming back hides names only, never values."""
    changed = WIDE_NEW.replace(b",3,4\n", b",3,9\n")
    problems, text = run("NER_routine.csv", WIDE_OLD, changed)
    assert problems == 1
    assert "content differs" in text.split("after renaming B back")[1]


def test_renamed_columns_in_another_order_pass_and_say_so() -> None:
    """Niger: the two configs list the renamed indicators in another order, so their columns move."""
    moved = b"YEAR,ADM2_ID,CONF,PRES_PREGNANT_WOMEN,CONF_PREGNANT_WOMEN\n2023,a,5,2,1\n2024,b,6,4,3\n"
    problems, text = run("NER_routine.csv", WIDE_OLD, moved)
    assert problems == 0, text
    assert "ok   NER_routine.csv" in text
    assert "columns same, in another order" in text
    assert "content identical" in text


def test_another_column_order_without_renaming_is_still_a_problem() -> None:
    """Only a renamed table is let off its column order: elsewhere the order stays strict."""
    problems, text = run("BFA_x.csv", b"YEAR,CASES\n2023,1\n", b"CASES,YEAR\n1,2023\n")
    assert problems == 1
    assert "after renaming" not in text


def test_indicator_values_renamed_by_adr_0051_pass_once_renamed_back() -> None:
    """Niger's outliers_detected table: a long table holds the names as INDICATOR values."""
    problems, text = run("NER_routine_outliers_detected.csv", LONG_OLD, LONG_NEW)
    assert problems == 0, text
    assert "0 column(s), 1 INDICATOR value(s)" in text


def test_a_table_without_the_renamed_names_is_described_once() -> None:
    """Only tables that hold a renamed name pay for the second description."""
    assert "renamed" not in describe_file("BFA_x.csv", b"YEAR,CASES\n2023,1\n")
    assert "renamed" in describe_file("NER_routine.csv", WIDE_OLD)


def test_another_rename_map_can_be_given() -> None:
    """The map is a parameter: ADR 0051's is only the default."""
    old, new = b"YEAR,OLD_NAME\n2023,1\n", b"YEAR,NEW_NAME\n2023,1\n"
    renames = {"NEW_NAME": "OLD_NAME"}
    a = summary("ref", {"x.csv": old})
    b = summary("rc", {"x.csv": new})
    assert compare(a, b)[1] == 1
    a["datasets"]["snt-x"]["files"]["x.csv"] = describe_file("x.csv", old, renames)
    b["datasets"]["snt-x"]["files"]["x.csv"] = describe_file("x.csv", new, renames)
    assert compare(a, b)[1] == 0


def test_the_renamed_description_holds_no_value() -> None:
    """Names, counts and hashes only (ADR 0053), as in the rest of the summary."""
    described = json.dumps(describe_file("NER_routine.csv", WIDE_OLD.replace(b"5,1,2", b"5,77777,2")))
    assert "77777" not in described


def test_an_older_summary_without_the_renamed_description_still_fails() -> None:
    """Nothing is passed on a summary that cannot show the tables are the same."""
    a, b = summary("ref", {"NER_routine.csv": WIDE_OLD}), summary("rc", {"NER_routine.csv": WIDE_NEW})
    del a["datasets"]["snt-x"]["files"]["NER_routine.csv"]["renamed"]
    assert compare(a, b)[1] == 1
