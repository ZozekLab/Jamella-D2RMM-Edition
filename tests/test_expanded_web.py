"""Integration tests for configurable D2RMM storage layouts."""

import pytest

from flask import template_rendered
from test_items import BASE, _client, _csrf
from dataclasses import replace

import re

from hero_editor import items as I
from hero_editor.d2s import D2S, MODE_LOD
from hero_editor.config import Settings
from hero_editor.webapp import create_app
from conftest import NOT_RUNNING
from html.parser import HTMLParser
from pathlib import Path
from hero_editor.workspace import Workspace, SaveRefused

def _open_character(cl):
    response = cl.get("/", base_url=BASE)
    assert response.status_code == 200

    csrf = _csrf(response.get_data(as_text=True))

    response = cl.post(
        "/open",
        data={
            "csrf": csrf,
            "filename": "Existing.d2s",
        },
        base_url=BASE,
    )

    assert response.status_code == 302

    return response.headers["Location"]


def _rendered_grids(app, cl, url):
    captured = []

    def record(sender, template, context, **extra):
        if "grids" in context:
            captured.append(context["grids"])

    with template_rendered.connected_to(record, app):
        response = cl.get(url, base_url=BASE)

    assert response.status_code == 200
    assert captured, "No storage grids found in template context"

    return captured[-1]

@pytest.mark.parametrize(
    "inv, stash, cube, expected",
    [
        (False, False, False, [(10, 4), (10, 10), (3, 4)]),
        (True,  False, False, [(13, 8), (10, 10), (3, 4)]),
        (False, True,  False, [(10, 4), (16, 13), (3, 4)]),
        (False, False, True,  [(10, 4), (10, 10), (6, 4)]),
        (True,  True,  False, [(13, 8), (16, 13), (3, 4)]),
        (True,  False, True,  [(13, 8), (10, 10), (6, 4)]),
        (False, True,  True,  [(10, 4), (16, 13), (6, 4)]),
        (True,  True,  True,  [(13, 8), (16, 13), (6, 4)]),
    ],
)
def test_web_storage_layouts(env, inv, stash, cube, expected):
    settings = env["settings"]

    settings.expanded_inventory = inv
    settings.expanded_stash = stash
    settings.expanded_cube = cube

    app, cl = _client(env)
    url = _open_character(cl)

    grids = _rendered_grids(app, cl, url)

    by_key = {
        grid["key"]: grid
        for grid in grids.values()
    }

    for key, (width, height) in zip(
        ("inventory", "stash", "cube"),
        expected,
    ):
        grid = by_key[key]

        assert grid["w"] == width
        assert grid["h"] == height

        assert len(grid["free"]) == height
        assert all(
            len(row) == width
            for row in grid["free"]
        )

def test_web_runtime_layout_change(env):
    app, cl = _client(env)
    url = _open_character(cl)

    before = _rendered_grids(app, cl, url)
    before = {g["key"]: g for g in before.values()}

    assert (before["inventory"]["w"], before["inventory"]["h"]) == (10, 4)
    assert (before["stash"]["w"], before["stash"]["h"]) == (10, 10)
    assert (before["cube"]["w"], before["cube"]["h"]) == (3, 4)

    # Change settings without restarting Flask
    settings = app.config["SETTINGS"]
    settings.expanded_inventory = True
    settings.expanded_stash = True
    settings.expanded_cube = True

    after = _rendered_grids(app, cl, url)
    after = {g["key"]: g for g in after.values()}

    assert (after["inventory"]["w"], after["inventory"]["h"]) == (13, 8)
    assert (after["stash"]["w"], after["stash"]["h"]) == (16, 13)
    assert (after["cube"]["w"], after["cube"]["h"]) == (6, 4)

    # Restore vanilla settings
    settings.expanded_inventory = False
    settings.expanded_stash = False
    settings.expanded_cube = False

    restored = _rendered_grids(app, cl, url)
    restored = {g["key"]: g for g in restored.values()}

    for key in ("inventory", "stash", "cube"):
        assert restored[key]["w"] == before[key]["w"]
        assert restored[key]["h"] == before[key]["h"]

def test_web_app_isolation(env):
    vanilla_env = dict(env)
    expanded_env = dict(env)

    vanilla_env["settings"] = replace(env["settings"])

    expanded_env["settings"] = replace(
        env["settings"],
        expanded_inventory=True,
        expanded_stash=True,
        expanded_cube=True,
    )

    vanilla_app, vanilla_cl = _client(vanilla_env)
    expanded_app, expanded_cl = _client(expanded_env)

    vanilla_url = _open_character(vanilla_cl)
    expanded_url = _open_character(expanded_cl)

    vanilla = _rendered_grids(
        vanilla_app, vanilla_cl, vanilla_url
    )

    expanded = _rendered_grids(
        expanded_app, expanded_cl, expanded_url
    )

    vanilla = {g["key"]: g for g in vanilla.values()}
    expanded = {g["key"]: g for g in expanded.values()}

    assert (vanilla["inventory"]["w"], vanilla["inventory"]["h"]) == (10, 4)
    assert (expanded["inventory"]["w"], expanded["inventory"]["h"]) == (13, 8)

    assert (vanilla["stash"]["w"], vanilla["stash"]["h"]) == (10, 10)
    assert (expanded["stash"]["w"], expanded["stash"]["h"]) == (16, 13)

    assert (vanilla["cube"]["w"], vanilla["cube"]["h"]) == (3, 4)
    assert (expanded["cube"]["w"], expanded["cube"]["h"]) == (6, 4)

    # Expanded app must not affect the vanilla app
    again = _rendered_grids(
        vanilla_app, vanilla_cl, vanilla_url
    )

    again = {g["key"]: g for g in again.values()}

    assert (again["inventory"]["w"], again["inventory"]["h"]) == (10, 4)
    assert (again["stash"]["w"], again["stash"]["h"]) == (10, 10)
    assert (again["cube"]["w"], again["cube"]["h"]) == (3, 4)

# HTTP item placement tests

@pytest.mark.parametrize(
    "expanded, page, x, y",
    [
        (True,  "inventory", 12, 7),
        (True,  "stash",     15, 12),
        (True,  "cube",       5, 3),
        (False, "inventory", 12, 7),
        (False, "stash",     15, 12),
        (False, "cube",       5, 3),
    ],
)
def test_web_move_storage_boundaries(env, expanded, page, x, y):
    settings = env["settings"]

    settings.expanded_inventory = expanded
    settings.expanded_stash = expanded
    settings.expanded_cube = expanded

    app, cl = _client(env)
    T = app.config["GAMEDATA"].item_tables

    url = _open_character(cl)
    token = url.rstrip("/").split("/")[-1]

    staged_path = (
        env["home"] / "staging" / token / "staged.d2s"
    )

    def read_block():
        c = D2S.parse(staged_path.read_bytes())

        return I.ItemBlock.parse(
            bytes(c.tail),
            T,
            expansion=c.mode >= MODE_LOD,
            has_merc=bool(c.merc_id),
            grids=I.build_grids(
                expanded, expanded, expanded
            ),
        )

    def add_item(code):
        html = cl.get(url, base_url=BASE).get_data(as_text=True)

        csrf = _csrf(html)
        rev = re.search(
            r'name="rev" value="([0-9a-f]+)"', html
        ).group(1)

        response = cl.post(
            f"/edit/{token}/items/add",
            data={
                "csrf": csrf,
                "rev": rev,
                "code": code,
                "page": "inventory",
                "qdiff": "0",
                "count": "1",
            },
            base_url=BASE,
        )

        assert response.status_code == 302

    if page == "cube":
        add_item("box")
        assert read_block().has_cube()

    add_item("r33")

    blk = read_block()
    item = next(it for it in blk.player if it.code == "r33")

    original = (item.page, item.x, item.y)
    before = staged_path.read_bytes()

    html = cl.get(url, base_url=BASE).get_data(as_text=True)

    csrf = _csrf(html)
    rev = re.search(
        r'name="rev" value="([0-9a-f]+)"', html
    ).group(1)

    response = cl.post(
        f"/edit/{token}/items/{item.uid}/move",
        data={
            "csrf": csrf,
            "rev": rev,
            "page": page,
            "x": str(x),
            "y": str(y),
        },
        base_url=BASE,
    )

    assert response.status_code == 302

    blk = read_block()
    item = next(it for it in blk.player if it.code == "r33")

    actual = (item.page, item.x, item.y)

    if expanded:
        assert actual == (I.PAGE_KEYS[page], x, y)
    else:
        assert actual == original
        assert staged_path.read_bytes() == before

# Setup form tests

STORAGE_OPTIONS = (
    "expanded_inventory",
    "expanded_stash",
    "expanded_cube",
)


def _submit_storage_settings(cl, settings, enabled):
    response = cl.get("/setup", base_url=BASE)
    assert response.status_code == 200

    csrf = _csrf(response.get_data(as_text=True))

    data = {
        "csrf": csrf,
        "game_dir": settings.game_dir,
        "save_dir": settings.save_dir,
    }

    for option in enabled:
        data[option] = "1"

    response = cl.post(
        "/setup",
        data=data,
        base_url=BASE,
    )

    assert response.status_code == 302

    return response


def _checkbox_checked(html, name):
    match = re.search(
        rf'<input\b[^>]*\bname="{re.escape(name)}"[^>]*>',
        html,
    )

    assert match is not None, f"Checkbox missing: {name}"

    return bool(re.search(r"\bchecked\b", match.group(0)))

@pytest.mark.parametrize(
    "inv, stash, cube",
    [
        (False, False, False),
        (True,  False, False),
        (False, True,  False),
        (False, False, True),
        (True,  True,  False),
        (True,  False, True),
        (False, True,  True),
        (True,  True,  True),
    ],
)
def test_setup_storage_options(env, inv, stash, cube):
    app, cl = _client(env)
    settings = app.config["SETTINGS"]

    expected = dict(zip(
        STORAGE_OPTIONS,
        (inv, stash, cube),
    ))

    # Start with opposite values to test both enabling
    # and disabling every option.
    for name, value in expected.items():
        setattr(settings, name, not value)

    enabled = [
        name for name, value in expected.items()
        if value
    ]

    _submit_storage_settings(cl, settings, enabled)

    # Verify live application settings
    for name, value in expected.items():
        assert getattr(settings, name) is value

    # Verify persisted settings
    loaded = Settings.load()

    for name, value in expected.items():
        assert getattr(loaded, name) is value

    # Verify rendered checkbox states
    response = cl.get("/setup", base_url=BASE)
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    for name, value in expected.items():
        assert _checkbox_checked(html, name) is value

def test_setup_storage_persistence_after_restart(env):
    app, cl = _client(env)

    _submit_storage_settings(
        cl,
        app.config["SETTINGS"],
        ["expanded_inventory", "expanded_cube"],
    )

    # Create a new application using persisted settings
    restarted = create_app(
        tasklist_runner=NOT_RUNNING
    )

    restarted.config["TESTING"] = True

    settings = restarted.config["SETTINGS"]

    assert settings.expanded_inventory is True
    assert settings.expanded_stash is False
    assert settings.expanded_cube is True

    new_client = restarted.test_client()

    response = new_client.get("/setup", base_url=BASE)
    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert _checkbox_checked(html, "expanded_inventory")
    assert not _checkbox_checked(html, "expanded_stash")
    assert _checkbox_checked(html, "expanded_cube")

# Move form HTML tests

class MoveFormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_move_form = False
        self.options = {}
        self.inputs = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "form":
            self.in_move_form = attrs.get(
                "action", ""
            ).endswith("/move")

        if not self.in_move_form:
            return

        if tag == "option" and "data-max-x" in attrs:
            self.options[attrs["value"]] = (
                int(attrs["data-max-x"]),
                int(attrs["data-max-y"]),
            )

        if tag == "input" and attrs.get("name") in ("x", "y"):
            self.inputs[attrs["name"]] = attrs

    def handle_endtag(self, tag):
        if tag == "form":
            self.in_move_form = False


def _move_form(env, expanded, with_cube, select_cube=False):
    settings = env["settings"]

    settings.expanded_inventory = expanded
    settings.expanded_stash = expanded
    settings.expanded_cube = expanded

    app, cl = _client(env)
    T = app.config["GAMEDATA"].item_tables

    url = _open_character(cl)
    token = url.rstrip("/").split("/")[-1]

    codes = ["box", "r33"] if with_cube else ["r33"]

    for code in codes:
        html = cl.get(url, base_url=BASE).get_data(as_text=True)

        csrf = _csrf(html)
        rev = re.search(
            r'name="rev" value="([0-9a-f]+)"', html
        ).group(1)

        response = cl.post(
            f"/edit/{token}/items/add",
            data={
                "csrf": csrf,
                "rev": rev,
                "code": code,
                "page": "inventory",
                "qdiff": "0",
                "count": "1",
            },
            base_url=BASE,
        )

        assert response.status_code == 302

    staged = env["home"] / "staging" / token / "staged.d2s"
    c = D2S.parse(staged.read_bytes())

    blk = I.ItemBlock.parse(
        bytes(c.tail),
        T,
        expansion=c.mode >= MODE_LOD,
        has_merc=bool(c.merc_id),
        grids=I.build_grids(expanded, expanded, expanded),
    )

    code = "box" if select_cube else "r33"
    item = next(it for it in blk.player if it.code == code)

    response = cl.get(
        f"{url}?sel={item.uid}",
        base_url=BASE,
    )

    assert response.status_code == 200

    parser = MoveFormParser()
    parser.feed(response.get_data(as_text=True))

    assert parser.options
    assert "x" in parser.inputs
    assert "y" in parser.inputs

    return parser

@pytest.mark.parametrize(
    "expanded, expected",
    [
        (
            False,
            {
                "inventory": (9, 3),
                "stash": (9, 9),
                "cube": (2, 3),
            },
        ),
        (
            True,
            {
                "inventory": (12, 7),
                "stash": (15, 12),
                "cube": (5, 3),
            },
        ),
    ],
)
def test_move_form_coordinate_limits(env, expanded, expected):
    form = _move_form(env, expanded, with_cube=True)

    assert form.options == expected

    # Initial destination is inventory
    max_x, max_y = expected["inventory"]

    assert int(form.inputs["x"]["max"]) == max_x
    assert int(form.inputs["y"]["max"]) == max_y

    assert form.inputs["x"]["min"] == "0"
    assert form.inputs["y"]["min"] == "0"

    assert form.inputs["x"]["type"] == "number"
    assert form.inputs["y"]["type"] == "number"

    assert form.inputs["x"]["placeholder"] == "auto"
    assert form.inputs["y"]["placeholder"] == "auto"


@pytest.mark.parametrize("expanded", [False, True])
def test_move_form_without_cube(env, expanded):
    form = _move_form(env, expanded, with_cube=False)

    assert set(form.options) == {"inventory", "stash"}


@pytest.mark.parametrize("expanded", [False, True])
def test_move_form_cube_cannot_contain_itself(env, expanded):
    form = _move_form(
        env,
        expanded,
        with_cube=True,
        select_cube=True,
    )

    assert set(form.options) == {"inventory", "stash"}

# Storage layout interlock tests

def _prepare_storage_mismatch(env, page, x, y):
    settings = env["settings"]

    settings.expanded_inventory = True
    settings.expanded_stash = True
    settings.expanded_cube = True

    app, cl = _client(env)
    T = app.config["GAMEDATA"].item_tables

    url = _open_character(cl)
    token = url.rstrip("/").split("/")[-1]

    codes = ["box", "r33"] if page == "cube" else ["r33"]

    for code in codes:
        html = cl.get(url, base_url=BASE).get_data(as_text=True)

        response = cl.post(
            f"/edit/{token}/items/add",
            data={
                "csrf": _csrf(html),
                "rev": re.search(
                    r'name="rev" value="([0-9a-f]+)"', html
                ).group(1),
                "code": code,
                "page": "inventory",
                "qdiff": "0",
                "count": "1",
            },
            base_url=BASE,
        )

        assert response.status_code == 302

    staged = env["home"] / "staging" / token / "staged.d2s"

    c = D2S.parse(staged.read_bytes())

    blk = I.ItemBlock.parse(
        bytes(c.tail),
        T,
        expansion=c.mode >= MODE_LOD,
        has_merc=bool(c.merc_id),
        grids=I.build_grids(True, True, True),
    )

    item = next(it for it in blk.player if it.code == "r33")

    html = cl.get(url, base_url=BASE).get_data(as_text=True)

    response = cl.post(
        f"/edit/{token}/items/{item.uid}/move",
        data={
            "csrf": _csrf(html),
            "rev": re.search(
                r'name="rev" value="([0-9a-f]+)"', html
            ).group(1),
            "page": page,
            "x": str(x),
            "y": str(y),
        },
        base_url=BASE,
    )

    assert response.status_code == 302

    c = D2S.parse(staged.read_bytes())

    blk = I.ItemBlock.parse(
        bytes(c.tail),
        T,
        expansion=c.mode >= MODE_LOD,
        has_merc=bool(c.merc_id),
        grids=I.build_grids(True, True, True),
    )

    moved = next(it for it in blk.player if it.code == "r33")

    assert moved.page == I.PAGE_KEYS[page]
    assert (moved.x, moved.y) == (x, y)

    return app, cl, url, token, staged, moved.uid

@pytest.mark.parametrize(
    "page, x, y, option",
    [
        ("inventory", 12, 7, "expanded_inventory"),
        ("stash", 15, 12, "expanded_stash"),
        ("cube", 5, 3, "expanded_cube"),
    ],
)
def test_storage_mismatch_interlock(env, page, x, y, option):
    app, cl, url, token, staged, uid = (
        _prepare_storage_mismatch(env, page, x, y)
    )

    settings = app.config["SETTINGS"]

    original = staged.read_bytes()

    # Capture valid request credentials before disabling storage
    html = cl.get(url, base_url=BASE).get_data(as_text=True)

    csrf = _csrf(html)
    rev = re.search(
        r'name="rev" value="([0-9a-f]+)"', html
    ).group(1)

    # Disable only the affected storage expansion
    setattr(settings, option, False)

    response = cl.get(url, base_url=BASE)

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    # Alarm and read-only interface
    assert "Storage layout mismatch" in html
    assert "Items are read-only" in html
    assert "Check D2RMM Expanded Storage options" in html
    assert f"({x},{y})" in html
    assert 'id="invroot"' not in html

    assert staged.read_bytes() == original

    # Attempt to bypass the UI interlock
    operations = [
        (
            "add",
            {
                "code": "r33",
                "page": "inventory",
                "qdiff": "0",
                "count": "1",
            },
        ),
        (
            f"{uid}/move",
            {
                "page": "inventory",
                "x": "8",
                "y": "0",
            },
        ),
        (f"{uid}/delete", {}),
        (f"{uid}/duplicate", {}),
    ]

    for action, fields in operations:
        response = cl.post(
            f"/edit/{token}/items/{action}",
            data={
                "csrf": csrf,
                "rev": rev,
                **fields,
            },
            base_url=BASE,
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "Storage layout mismatch" in (
            response.get_data(as_text=True)
        )

        # Every rejected operation must preserve all bytes
        assert staged.read_bytes() == original

    # Recovery: restore the correct storage configuration
    setattr(settings, option, True)

    response = cl.get(url, base_url=BASE)

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Storage layout mismatch" not in html
    assert "Items are read-only" not in html
    assert 'id="invroot"' in html

    assert staged.read_bytes() == original

    # Verify that item editing works again
    response = cl.post(
        f"/edit/{token}/items/{uid}/delete",
        data={
            "csrf": _csrf(html),
            "rev": rev,
        },
        base_url=BASE,
    )

    assert response.status_code == 302
    assert staged.read_bytes() != original

    c = D2S.parse(staged.read_bytes())

    blk = I.ItemBlock.parse(
        bytes(c.tail),
        app.config["GAMEDATA"].item_tables,
        expansion=c.mode >= MODE_LOD,
        has_merc=bool(c.merc_id),
        grids=I.build_grids(True, True, True),
    )

    assert not any(it.code == "r33" for it in blk.player)

# Final save safety interlock tests

@pytest.mark.parametrize(
    "page, x, y, option",
    [
        ("inventory", 12, 7, "expanded_inventory"),
        ("stash", 15, 12, "expanded_stash"),
        ("cube", 5, 3, "expanded_cube"),
    ],
)
@pytest.mark.parametrize(
    "items_already_saved",
    [False, True],
)
def test_workspace_storage_interlock(
    env, page, x, y, option, items_already_saved
):
    app, cl, url, token, staged, uid = (
        _prepare_storage_mismatch(env, page, x, y)
    )

    settings = app.config["SETTINGS"]
    T = app.config["GAMEDATA"].item_tables

    ws = Workspace(settings)

    target = Path(settings.save_dir) / "Existing.d2s"

    assert target.is_file()

    # For the unchanged-item scenario, first save
    # successfully using the correct configuration.
    if items_already_saved:
        ws.commit(
            token,
            runner=NOT_RUNNING,
            item_tables=T,
        )

        assert target.read_bytes() == staged.read_bytes()

    original_disk = target.read_bytes()
    original_staged = staged.read_bytes()

    if not items_already_saved:
        assert original_disk != original_staged

    # Record existing backup contents
    backups_before = set(
        Path(settings.backup_dir).rglob("*")
    )

    # Introduce a storage layout mismatch
    setattr(settings, option, False)

    with pytest.raises(
        SaveRefused,
        match="Storage layout mismatch",
    ):
        ws.commit(
            token,
            runner=NOT_RUNNING,
            item_tables=T,
        )

    # Neither the original save nor the staging
    # copy may be modified by a rejected operation.
    assert target.read_bytes() == original_disk
    assert staged.read_bytes() == original_staged

    # The interlock must act before backup creation.
    assert set(
        Path(settings.backup_dir).rglob("*")
    ) == backups_before

    # Recovery: restore the correct configuration.
    setattr(settings, option, True)

    ws.commit(
        token,
        runner=NOT_RUNNING,
        item_tables=T,
    )

    assert target.read_bytes() == original_staged

    # Verify the actual saved character.
    c = D2S.parse(target.read_bytes())

    blk = I.ItemBlock.parse(
        bytes(c.tail),
        T,
        expansion=c.mode >= MODE_LOD,
        has_merc=bool(c.merc_id),
        grids=I.build_grids(True, True, True),
    )

    item = next(
        it for it in blk.player
        if it.code == "r33"
    )

    assert item.page == I.PAGE_KEYS[page]
    assert (item.x, item.y) == (x, y)

    assert blk.storage_layout_problems(T) == []

# End-to-end save interlock tests

@pytest.mark.parametrize(
    "page, x, y, option",
    [
        ("inventory", 12, 7, "expanded_inventory"),
        ("stash", 15, 12, "expanded_stash"),
        ("cube", 5, 3, "expanded_cube"),
    ],
)
def test_http_storage_save_interlock(env, page, x, y, option):
    app, cl, url, token, staged, uid = (
        _prepare_storage_mismatch(env, page, x, y)
    )

    settings = app.config["SETTINGS"]

    target = Path(settings.save_dir) / "Existing.d2s"

    original_disk = target.read_bytes()
    original_staged = staged.read_bytes()

    assert original_disk != original_staged

    html = cl.get(url, base_url=BASE).get_data(as_text=True)
    csrf = _csrf(html)

    # Disable the affected storage expansion.
    setattr(settings, option, False)

    response = cl.post(
        f"/edit/{token}/save",
        data={"csrf": csrf},
        base_url=BASE,
        follow_redirects=True,
    )

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Storage layout mismatch" in html
    assert "Save refused." in html

    # The rejected save must not modify either file.
    assert target.read_bytes() == original_disk
    assert staged.read_bytes() == original_staged

    # Recovery: restore the correct configuration.
    setattr(settings, option, True)

    html = cl.get(url, base_url=BASE).get_data(as_text=True)

    response = cl.post(
        f"/edit/{token}/save",
        data={"csrf": _csrf(html)},
        base_url=BASE,
        follow_redirects=True,
    )

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    assert "Storage layout mismatch" not in html
    assert target.read_bytes() == original_staged
    assert staged.read_bytes() == original_staged
