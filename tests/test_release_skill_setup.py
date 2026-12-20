"""The `release` skill's setup helpers: refused tokens, and checking a config before its upload.

No network: OpenHEXA's answer and snt_lib's source are replaced by small stand-ins.
"""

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
