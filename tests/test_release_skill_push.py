"""The `release` skill's push of the old pipelines: what it creates, updates, skips and refuses.

Nothing is pushed: only the plan and the checks before it are tested.
"""

import json
from pathlib import Path

import pytest
from push_reference import PIPELINES, checked_source, checked_workspace, plan

REGISTRY = Path(__file__).resolve().parents[1] / "pipelines" / "registry.json"
VERSION = "snt_development@abc1234"


def installed(name: str, version: str) -> dict:
    """Build one pipeline as the workspace lists it.

    Returns
    -------
    dict
        The pipeline.
    """
    return {"name": name, "code": name.replace("_", "-"), "currentVersion": {"name": version}}


def test_the_list_is_the_20_snt_pipelines_of_the_registry() -> None:
    """A pipeline added to the repo must be added to the push too."""
    kinds = json.loads(REGISTRY.read_text(encoding="utf-8"))["pipelines"]
    assert sorted(PIPELINES) == sorted(name for name, entry in kinds.items() if entry["kind"] == "snt")


def test_an_empty_workspace_gets_everything_created() -> None:
    """The first run."""
    assert plan([], ["a", "b"], VERSION, update=False) == [("a", "create", None), ("b", "create", None)]


def test_a_second_run_creates_only_what_is_missing() -> None:
    """Running it twice must never duplicate a pipeline."""
    steps = plan([installed("a", VERSION)], ["a", "b"], VERSION, update=False)
    assert steps == [("a", "skip", "a"), ("b", "create", None)]


def test_another_version_is_left_alone_unless_asked() -> None:
    """When snt_development has moved, the maintainer decides to update."""
    old = [installed("a", "snt_development@0000000")]
    assert plan(old, ["a"], VERSION, update=False) == [("a", "outdated", "a")]
    assert plan(old, ["a"], VERSION, update=True) == [("a", "update", "a")]


def test_two_pipelines_of_the_same_name_stop_everything() -> None:
    """Nobody can tell which one the runs would use."""
    with pytest.raises(SystemExit, match="2 pipelines named a"):
        plan([installed("a", VERSION), installed("a", VERSION)], ["a"], VERSION, update=False)


@pytest.mark.parametrize(
    "slug", ["bfa-snt-process", "snt-v100-rc1-bfa-test", "snt-development", "x-snt-v100-ref-bfa"]
)
def test_only_a_reference_workspace_is_accepted(slug: str) -> None:
    """Never a live country workspace, never a candidate."""
    with pytest.raises(SystemExit, match="not a reference workspace"):
        checked_workspace(slug)


def test_reference_workspaces_are_accepted() -> None:
    """With and without a DHIS2 instance in the slug."""
    assert checked_workspace("snt-v100-ref-bfa") == "snt-v100-ref-bfa"
    assert checked_workspace("snt-v100-ref-ner-nmdr") == "snt-v100-ref-ner-nmdr"


def test_the_version_comes_from_the_folder_name(tmp_path: Path) -> None:
    """So that the name in OpenHEXA cannot disagree with the code pushed."""
    folder = tmp_path / "snt_development-abc1234def"
    for name in PIPELINES:
        (folder / name).mkdir(parents=True)
        (folder / name / "pipeline.py").touch()
    assert checked_source(str(folder)) == (folder, VERSION)


def test_an_incomplete_or_misnamed_folder_is_refused(tmp_path: Path) -> None:
    """Nothing is pushed from a half-extracted download."""
    folder = tmp_path / "snt_development-abc1234def"
    folder.mkdir()
    with pytest.raises(SystemExit, match="20 pipeline"):
        checked_source(str(folder))
    with pytest.raises(SystemExit, match="snt_development-<sha>"):
        checked_source(str(tmp_path))
