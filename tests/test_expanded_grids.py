"""Tests for D2RMM expanded storage support."""

import json

from hero_editor.config import Settings

import pytest

from hero_editor import items as I


def test_expanded_settings_defaults():
    settings = Settings()

    assert settings.expanded_inventory is False
    assert settings.expanded_stash is False
    assert settings.expanded_cube is False


def test_expanded_settings_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("D2RHE_HOME", str(tmp_path))

    settings = Settings(
        expanded_inventory=True,
        expanded_stash=True,
        expanded_cube=True,
    )
    settings.save()

    loaded = Settings.load()

    assert loaded == settings
    assert (tmp_path / "settings.json").is_file()


def test_expanded_settings_legacy_compatibility(tmp_path, monkeypatch):
    monkeypatch.setenv("D2RHE_HOME", str(tmp_path))

    legacy = {
        "game_dir": "test_game",
        "save_dir": "test_saves",
        "configured": True,
    }

    (tmp_path / "settings.json").write_text(
        json.dumps(legacy), encoding="utf-8"
    )

    settings = Settings.load()

    assert settings.game_dir == "test_game"
    assert settings.save_dir == "test_saves"
    assert settings.configured is True

    assert settings.expanded_inventory is False
    assert settings.expanded_stash is False
    assert settings.expanded_cube is False


def test_expanded_settings_independent_options(tmp_path, monkeypatch):
    monkeypatch.setenv("D2RHE_HOME", str(tmp_path))

    settings = Settings(
        expanded_inventory=True,
        expanded_stash=False,
        expanded_cube=True,
    )
    settings.save()

    loaded = Settings.load()

    assert loaded.expanded_inventory is True
    assert loaded.expanded_stash is False
    assert loaded.expanded_cube is True

# Storage layout dimensions

@pytest.mark.parametrize(
    "inv, stash, cube, expected_inv, expected_stash, expected_cube",
    [
        (False, False, False, (10, 4), (10, 10), (3, 4)),
        (True,  False, False, (13, 8), (10, 10), (3, 4)),
        (False, True,  False, (10, 4), (16, 13), (3, 4)),
        (False, False, True,  (10, 4), (10, 10), (6, 4)),
        (True,  True,  False, (13, 8), (16, 13), (3, 4)),
        (True,  False, True,  (13, 8), (10, 10), (6, 4)),
        (False, True,  True,  (10, 4), (16, 13), (6, 4)),
        (True,  True,  True,  (13, 8), (16, 13), (6, 4)),
    ],
)
def test_build_grids_combinations(
    inv, stash, cube,
    expected_inv, expected_stash, expected_cube,
):
    grids = I.build_grids(inv, stash, cube)

    assert grids[I.PAGE_INVENTORY][1:] == expected_inv
    assert grids[I.PAGE_STASH][1:] == expected_stash
    assert grids[I.PAGE_CUBE][1:] == expected_cube


def test_build_grids_default_matches_vanilla():
    assert I.build_grids() == I.GRIDS


def test_build_grids_does_not_modify_defaults():
    original = I.GRIDS.copy()

    expanded = I.build_grids(True, True, True)

    assert I.GRIDS == original
    assert expanded is not I.GRIDS


def test_build_grids_returns_independent_dicts():
    first = I.build_grids(True, True, True)
    second = I.build_grids(True, True, True)

    first[I.PAGE_INVENTORY] = ("Modified", 1, 1)

    assert second[I.PAGE_INVENTORY] == ("Inventory", 13, 8)

