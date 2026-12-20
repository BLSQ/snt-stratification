"""The `release` skill's setup helpers: refused tokens, and checking a config before its upload.

No network: OpenHEXA's answer and snt_lib's source are replaced by small stand-ins.
"""

from dataclasses import dataclass
from pathlib import Path

import pytest
import workspace_fetch
from check_config import differences, old_indicator_keys, validator_from

SOURCE = '''
import something_not_installed


def validate_config(config: dict) -> None:
    """Stand-in for snt_lib's."""
    if not config["SNT_CONFIG"].get("COUNTRY_CODE"):
        raise ValueError("SNT_CONFIG.COUNTRY_CODE is missing or empty")


def other() -> None:
    something_not_installed.run()
'''


def test_the_validator_runs_without_the_library_installed() -> None:
    """Only validate_config is taken from the library's file, so its other imports don't matter."""
    validate = validator_from(SOURCE)
    validate({"SNT_CONFIG": {"COUNTRY_CODE": "BFA"}})
    with pytest.raises(ValueError, match="COUNTRY_CODE"):
        validate({"SNT_CONFIG": {}})


def test_a_library_without_the_validator_is_named() -> None:
    """A wrong version must not look like a valid config."""
    with pytest.raises(SystemExit, match="validate_config"):
        validator_from("x = 1")


def test_differences_name_the_path_and_ignore_renamed_dataset_keys() -> None:
    """ADR 0049 renamed dataset keys, not slugs: only another slug is a difference."""
    like = {
        "SNT_CONFIG": {"COUNTRY_CODE": "BFA", "LEVEL": 5},
        "SNT_DATASET_IDENTIFIERS": {"DHIS2_INCIDENCE": "snt-dhis2-incidence"},
    }
    new = {
        "SNT_CONFIG": {"COUNTRY_CODE": "BFA", "LEVEL": 6},
        "SNT_DATASET_IDENTIFIERS": {"SNT_DHIS2_INCIDENCE": "snt-dhis2-incidence"},
        "EXTRA": ["a"],
    }
    assert differences(like, new) == [
        "EXTRA: only in this file",
        "SNT_CONFIG.LEVEL: 5 in the compared file, 6 here",
    ]
    new["SNT_DATASET_IDENTIFIERS"]["X"] = "snt-other"
    assert "dataset slug snt-other: only in this file" in differences(like, new)
    assert "dataset slug snt-other: only in the compared file" in differences(new, like)


def test_differences_do_not_call_the_compared_file_the_live_one() -> None:
    """--like is the live config for the reference, but the reference's config for the candidate."""
    lines = differences({"A": 1, "B": 2}, {"A": 3, "C": 4})
    assert lines
    assert not any("live" in line for line in lines)


def test_old_pregnant_woman_keys_are_found_in_a_config_with_the_new_dataset_keys() -> None:
    """validate_config() accepts them, then a "Pregnant Women" incidence run stops (ADR 0051)."""
    indicators = {"DHIS2_INDICATOR_DEFINITIONS": {"CONF_PREGNANT_WOMAN": ["x"], "CONF": ["y"]}}
    new = {"SNT_DATASET_IDENTIFIERS": {"SNT_DHIS2_EXTRACTS": "s"}, "DHIS2_DATA_DEFINITIONS": indicators}
    old = {"SNT_DATASET_IDENTIFIERS": {"DHIS2_DATASET_EXTRACTS": "s"}, "DHIS2_DATA_DEFINITIONS": indicators}
    assert old_indicator_keys(new) == ["CONF_PREGNANT_WOMAN"]
    assert old_indicator_keys(old) == []


def test_only_the_four_keys_of_adr_0051_are_old() -> None:
    """ADR 0051 §5 leaves country keys alone: Niger's MAL…_PREGNANT_WOMAN keys stay singular."""
    renamed = ["CONF_PREGNANT_WOMAN", "PRES_PREGNANT_WOMAN", "SUSP_PREGNANT_WOMAN", "TEST_PREGNANT_WOMAN"]
    country = ["MALADM_PREGNANT_WOMAN", "MALDTH_PREGNANT_WOMAN", "MALSEV_PREGNANT_WOMAN"]
    plural = ["CONF_PREGNANT_WOMEN"]
    indicators = {"DHIS2_INDICATOR_DEFINITIONS": {k: ["x"] for k in renamed + country + plural}}
    config = {"SNT_DATASET_IDENTIFIERS": {"SNT_DHIS2_EXTRACTS": "s"}, "DHIS2_DATA_DEFINITIONS": indicators}
    assert old_indicator_keys(config) == renamed


def test_a_refused_token_is_called_that(monkeypatch: pytest.MonkeyPatch) -> None:
    """OpenHEXA answers UNAUTHENTICATED here, but NOT_FOUND when asked for a file."""

    def refuse(*_: object) -> dict:
        raise RuntimeError("[{'extensions': {'code': 'UNAUTHENTICATED'}}]")

    monkeypatch.setattr(workspace_fetch, "graphql", refuse)
    with pytest.raises(SystemExit, match="token saved for snt-x is refused"):
        workspace_fetch.require_access("snt-x")


def test_a_network_error_is_not_called_a_refused_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """Asking for a new token would not help."""

    def drop(*_: object) -> dict:
        raise ConnectionError("no network")

    monkeypatch.setattr(workspace_fetch, "graphql", drop)
    with pytest.raises(ConnectionError):
        workspace_fetch.require_access("snt-x")


@dataclass
class FakeFile:
    """A dataset file whose download URL is its content."""

    download_url: bytes


class FakeVersion:
    """A version of SNT_CONFIGURATION holding one SNT_config.json."""

    def __init__(self, name: str, content: bytes | None) -> None:
        self.name, self.id, self.content = name, f"id-{name}", content

    def get_file(self, filename: str) -> FakeFile | None:
        """Return SNT_config.json, if this version holds it.

        Returns
        -------
        FakeFile | None
            The file, or None as the SDK answers for a missing one.
        """
        return FakeFile(self.content) if filename == "SNT_config.json" and self.content else None


class FakeDataset:
    """SNT_CONFIGURATION with its versions, the latest first."""

    def __init__(self, *versions: FakeVersion) -> None:
        self.versions = list(versions)
        self.latest_version = versions[0] if versions else None


class FakeResponse:
    """What requests.get returns, for a URL that is the content itself."""

    def __init__(self, content: bytes) -> None:
        self.content = content

    def raise_for_status(self) -> None:
        """Never fails."""


@pytest.fixture
def config_dataset(monkeypatch: pytest.MonkeyPatch) -> FakeDataset:
    """A workspace whose SNT_CONFIGURATION has two versions, and downloads that need no network.

    Returns
    -------
    FakeDataset
        The dataset, latest version ``new``, older ``old``.
    """
    dataset = FakeDataset(FakeVersion("new", b'{"v": 2}'), FakeVersion("old", b'{"v": 1}'))
    monkeypatch.setattr(workspace_fetch.workspace, "get_dataset", lambda slug: dataset)
    monkeypatch.setattr(workspace_fetch.requests, "get", lambda url, timeout: FakeResponse(url))
    return dataset


def test_config_from_the_dataset_is_its_latest_version(config_dataset: FakeDataset, tmp_path: Path) -> None:
    """A workspace on this repo's pipelines: the version they read, named with its id for the report."""
    target = workspace_fetch.save_config("snt-x", "dataset", None, tmp_path)
    assert target == tmp_path / "SNT_config.json"
    assert target.read_bytes() == b'{"v": 2}'


def test_config_from_a_named_version(
    config_dataset: FakeDataset, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    """--version picks an older one, and the output names it with its id."""
    workspace_fetch.save_config("snt-x", "dataset", "old", tmp_path)
    assert (tmp_path / "SNT_config.json").read_bytes() == b'{"v": 1}'
    assert "version old, id id-old" in capsys.readouterr().out
    (tmp_path / "SNT_config.json").unlink()
    with pytest.raises(SystemExit, match="no version named missing"):
        workspace_fetch.save_config("snt-x", "dataset", "missing", tmp_path)


def test_config_is_never_written_over_an_existing_one(config_dataset: FakeDataset, tmp_path: Path) -> None:
    """A saved live config must not be replaced by a second fetch."""
    (tmp_path / "SNT_config.json").write_text("{}")
    with pytest.raises(SystemExit, match="not replaced"):
        workspace_fetch.save_config("snt-x", "dataset", None, tmp_path)
    assert (tmp_path / "SNT_config.json").read_text() == "{}"


def test_config_from_files_reads_the_old_pipelines_place(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A workspace on the old pipelines: configuration/SNT_config.json, whatever datasets it has."""
    asked = []
    monkeypatch.setattr(workspace_fetch, "download_object", lambda slug, key: asked.append(key) or b"{}")
    workspace_fetch.save_config("snt-live", "files", None, tmp_path)
    assert asked == ["configuration/SNT_config.json"]
    with pytest.raises(SystemExit, match="needs --from dataset"):
        workspace_fetch.save_config("snt-live", "files", "v1", tmp_path / "other")


def test_a_workspace_without_the_dataset_points_to_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The SDK raises for a missing dataset: say what to try instead."""

    def missing(slug: str) -> None:
        raise ValueError("does not exist")

    monkeypatch.setattr(workspace_fetch.workspace, "get_dataset", missing)
    with pytest.raises(SystemExit, match="--from files"):
        workspace_fetch.save_config("snt-x", "dataset", None, tmp_path)
    assert not (tmp_path / "SNT_config.json").exists()


def test_a_config_that_is_not_json_is_not_written(config_dataset: FakeDataset, tmp_path: Path) -> None:
    """An HTML error page saved as SNT_config.json would pass for a config."""
    config_dataset.latest_version.content = b"<html>"
    with pytest.raises(SystemExit, match="not JSON"):
        workspace_fetch.save_config("snt-x", "dataset", None, tmp_path)
    assert not (tmp_path / "SNT_config.json").exists()
