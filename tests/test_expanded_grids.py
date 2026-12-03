"""Tests for D2RMM expanded storage support."""

import json

from hero_editor.config import Settings

import pytest

from hero_editor import items as I

from item_fixture import block
from test_items import _fresh
from hero_editor.d2s import MODE_LOD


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

# ItemBlock storage layout isolation

def test_itemblock_default_grids():
    block = I.ItemBlock(player=[], pre=b"")

    assert block.grids == I.build_grids()
    assert block.grids is not I.GRIDS


def test_itemblock_independent_grids():
    vanilla = I.ItemBlock(player=[], pre=b"")

    expanded = I.ItemBlock(
        player=[],
        pre=b"",
        grids=I.build_grids(True, True, True),
    )

    assert vanilla.grids[I.PAGE_INVENTORY][1:] == (10, 4)
    assert expanded.grids[I.PAGE_INVENTORY][1:] == (13, 8)

    assert vanilla.grids[I.PAGE_STASH][1:] == (10, 10)
    assert expanded.grids[I.PAGE_STASH][1:] == (16, 13)

    assert vanilla.grids[I.PAGE_CUBE][1:] == (3, 4)
    assert expanded.grids[I.PAGE_CUBE][1:] == (6, 4)


def test_itemblock_default_grids_are_independent():
    first = I.ItemBlock(player=[], pre=b"")
    second = I.ItemBlock(player=[], pre=b"")

    first.grids[I.PAGE_INVENTORY] = ("Inventory", 13, 8)

    assert second.grids[I.PAGE_INVENTORY][1:] == (10, 4)
    assert I.GRIDS[I.PAGE_INVENTORY][1:] == (10, 4)

# Functional backend tests

@pytest.fixture
def T():
    return I.ItemTables(block())


def _storage_block(T, grids=None):
    c = _fresh()

    return I.ItemBlock.parse(
        bytes(c.tail),
        T,
        expansion=c.mode >= MODE_LOD,
        has_merc=bool(c.merc_id),
        grids=grids,
    )

def test_parse_default_grids(T):
    blk = _storage_block(T)

    assert blk.grids == I.GRIDS
    assert blk.grids is not I.GRIDS


def test_parse_expanded_grids(T):
    grids = I.build_grids(True, True, True)
    blk = _storage_block(T, grids)

    assert blk.grids == grids
    assert blk.grids is not grids


def test_parse_grid_isolation(T):
    grids = I.build_grids(True, True, True)

    first = _storage_block(T, grids)
    second = _storage_block(T, grids)

    first.grids[I.PAGE_INVENTORY] = ("Inventory", 10, 4)

    assert second.grids[I.PAGE_INVENTORY][1:] == (13, 8)
    assert grids[I.PAGE_INVENTORY][1:] == (13, 8)
    assert I.GRIDS[I.PAGE_INVENTORY][1:] == (10, 4)

@pytest.mark.parametrize(
    "page, width, height",
    [
        (I.PAGE_INVENTORY, 13, 8),
        (I.PAGE_STASH, 16, 13),
        (I.PAGE_CUBE, 6, 4),
    ],
)
def test_expanded_grid_boundaries(T, page, width, height):
    blk = _storage_block(
        T, I.build_grids(True, True, True)
    )

    if page == I.PAGE_CUBE:
        blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    # Last valid cell
    assert blk.fits(T, page, width - 1, height - 1, 1, 1)

    # Outside horizontal boundary
    assert not blk.fits(T, page, width, height - 1, 1, 1)

    # Outside vertical boundary
    assert not blk.fits(T, page, width - 1, height, 1, 1)

    # Item extending beyond horizontal boundary
    assert not blk.fits(T, page, width - 1, height - 1, 2, 1)

    # Item extending beyond vertical boundary
    assert not blk.fits(T, page, width - 1, height - 1, 1, 2)

    # Negative coordinates
    assert not blk.fits(T, page, -1, 0, 1, 1)
    assert not blk.fits(T, page, 0, -1, 1, 1)

# Storage capacity tests

@pytest.mark.parametrize(
    "expanded, page, width, height",
    [
        (False, I.PAGE_INVENTORY, 10, 4),
        (False, I.PAGE_STASH, 10, 10),
        (False, I.PAGE_CUBE, 3, 4),
        (True, I.PAGE_INVENTORY, 13, 8),
        (True, I.PAGE_STASH, 16, 13),
        (True, I.PAGE_CUBE, 6, 4),
    ],
)
def test_storage_capacity(T, expanded, page, width, height):
    blk = _storage_block(
        T, I.build_grids(expanded, expanded, expanded)
    )

    if page == I.PAGE_CUBE:
        blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    capacity = width * height

    for _ in range(capacity):
        blk.add(T, I.build_item(T, "r33"), page)

    stored = [
        it for it in blk.player
        if it.mode == I.MODE_STORED and it.page == page
    ]

    assert len(stored) == capacity

    grid = blk.occupancy(T, page)

    assert len(grid) == height
    assert all(len(row) == width for row in grid)
    assert all(all(row) for row in grid)

    assert blk.free_slot(T, page, 1, 1) is None

    with pytest.raises(I.ItemEditError, match="no free"):
        blk.add(T, I.build_item(T, "r33"), page)

    # Rejected operation must not add another item
    assert len([
        it for it in blk.player
        if it.mode == I.MODE_STORED and it.page == page
    ]) == capacity

# Explicit item placement and collision tests

@pytest.mark.parametrize(
    "page, x, y",
    [
        (I.PAGE_INVENTORY, 12, 7),
        (I.PAGE_STASH, 15, 12),
        (I.PAGE_CUBE, 5, 3),
    ],
)
def test_expanded_move_and_collision(T, page, x, y):
    blk = _storage_block(
        T, I.build_grids(True, True, True)
    )

    if page == I.PAGE_CUBE:
        blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    first = blk.add(T, I.build_item(T, "r33"), I.PAGE_INVENTORY)
    second = blk.add(T, I.build_item(T, "r33"), I.PAGE_INVENTORY)

    # Move to the last valid cell
    moved = blk.move(T, first.uid, page, x, y)

    assert (moved.page, moved.x, moved.y) == (page, x, y)

    # Occupied cell must reject another item
    assert not blk.fits(T, page, x, y, 1, 1)

    # Remember second item's original location
    original = (second.page, second.x, second.y)

    # Reject collision
    with pytest.raises(I.ItemEditError):
        blk.move(T, second.uid, page, x, y)

    # Reject placement outside the grid
    with pytest.raises(I.ItemEditError):
        blk.move(T, second.uid, page, x + 1, y)

    with pytest.raises(I.ItemEditError):
        blk.move(T, second.uid, page, x, y + 1)

    # Rejected moves must preserve original location
    current = next(it for it in blk.player if it.uid == second.uid)

    assert (current.page, current.x, current.y) == original

    # Original destination must remain occupied
    current = next(it for it in blk.player if it.uid == first.uid)

    assert (current.page, current.x, current.y) == (page, x, y)

@pytest.mark.parametrize(
    "page, x, y",
    [
        (I.PAGE_INVENTORY, 12, 7),
        (I.PAGE_STASH, 15, 12),
        (I.PAGE_CUBE, 5, 3),
    ],
)
def test_vanilla_rejects_expanded_coordinates(T, page, x, y):
    blk = _storage_block(T)

    if page == I.PAGE_CUBE:
        blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    item = blk.add(T, I.build_item(T, "r33"), I.PAGE_INVENTORY)

    original = (item.page, item.x, item.y)

    with pytest.raises(I.ItemEditError):
        blk.move(T, item.uid, page, x, y)

    current = next(it for it in blk.player if it.uid == item.uid)

    assert (current.page, current.x, current.y) == original

# Expanded storage binary round-trip

def test_expanded_save_roundtrip(T):
    c = _fresh()
    grids = I.build_grids(True, True, True)

    blk = I.ItemBlock.parse(
        bytes(c.tail),
        T,
        expansion=c.mode >= MODE_LOD,
        has_merc=bool(c.merc_id),
        grids=grids,
    )

    blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    destinations = [
        (I.PAGE_INVENTORY, 12, 7),
        (I.PAGE_STASH, 15, 12),
        (I.PAGE_CUBE, 5, 3),
    ]

    for page, x, y in destinations:
        item = blk.add(
            T, I.build_item(T, "r33"), I.PAGE_INVENTORY
        )
        blk.move(T, item.uid, page, x, y)

    # Serialize the modified character
    c.tail = bytearray(blk.to_tail())
    saved = c.to_bytes()

    # Parse the serialized character
    restored = type(c).parse(saved)

    restored_blk = I.ItemBlock.parse(
        bytes(restored.tail),
        T,
        expansion=restored.mode >= MODE_LOD,
        has_merc=bool(restored.merc_id),
        grids=grids,
    )

    # Verify that the cube and all three runes survived
    assert restored_blk.has_cube()
    assert len(restored_blk.player) == 4

    actual = sorted(
        (it.page, it.x, it.y)
        for it in restored_blk.player
        if it.code == "r33"
    )

    assert actual == sorted(destinations)

    # Verify binary round-trip
    assert restored_blk.to_tail() == bytes(restored.tail)

    restored.tail = bytearray(restored_blk.to_tail())

    assert restored.to_bytes() == saved

# Storage layout safety tests

@pytest.mark.parametrize(
    "page, x, y",
    [
        (I.PAGE_INVENTORY, 12, 7),
        (I.PAGE_STASH, 15, 12),
        (I.PAGE_CUBE, 5, 3),
    ],
)
def test_storage_layout_mismatch(T, page, x, y):
    expanded = I.build_grids(True, True, True)

    blk = _storage_block(T, expanded)

    if page == I.PAGE_CUBE:
        blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    item = blk.add(T, I.build_item(T, "r33"), I.PAGE_INVENTORY)
    blk.move(T, item.uid, page, x, y)

    # Valid expanded layout
    assert blk.storage_layout_problems(T) == []

    original = blk.to_tail()

    # Simulate disabling expanded storage
    blk.grids = I.build_grids()

    problems = blk.storage_layout_problems(T)

    assert len(problems) == 1
    assert "r33" in problems[0]
    assert f"({x},{y})" in problems[0]
    assert "outside the configured" in problems[0]

    # Detection must not modify item bytes
    assert blk.to_tail() == original

    # Restore the correct configuration
    blk.grids = expanded

    assert blk.storage_layout_problems(T) == []
    assert blk.to_tail() == original

@pytest.mark.parametrize(
    "page, x, y",
    [
        (I.PAGE_INVENTORY, 9, 3),
        (I.PAGE_STASH, 9, 9),
        (I.PAGE_CUBE, 2, 2),
    ],
)
def test_storage_layout_partial_overflow(T, page, x, y):
    blk = _storage_block(
        T, I.build_grids(True, True, True)
    )

    if page == I.PAGE_CUBE:
        blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    item = blk.add(T, I.build_item(T, "buc"), I.PAGE_INVENTORY)
    blk.move(T, item.uid, page, x, y)

    assert blk.storage_layout_problems(T) == []

    original = blk.to_tail()

    blk.grids = I.build_grids()

    problems = blk.storage_layout_problems(T)

    assert len(problems) == 1
    assert "buc" in problems[0]
    assert "size 2x2" in problems[0]
    assert "outside the configured" in problems[0]

    assert blk.to_tail() == original

@pytest.mark.parametrize("expanded", [False, True])
def test_storage_layout_no_false_alarms(T, expanded):
    blk = _storage_block(
        T, I.build_grids(expanded, expanded, expanded)
    )

    blk.add(T, I.build_item(T, "box"), I.PAGE_INVENTORY)

    for page in (
        I.PAGE_INVENTORY,
        I.PAGE_STASH,
        I.PAGE_CUBE,
    ):
        blk.add(T, I.build_item(T, "r33"), page)
        blk.add(T, I.build_item(T, "buc"), page)

    original = blk.to_tail()

    assert blk.storage_layout_problems(T) == []
    assert blk.to_tail() == original
