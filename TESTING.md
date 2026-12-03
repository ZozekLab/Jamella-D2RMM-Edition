# Testing

## Running the tests
- **Windows:** double-click `run_tests.bat` (uses the editor's `.venv`, installs the pinned
  test packages from `requirements-dev.txt` on first use, then runs `pytest -v tests`).
- **Any OS (developers):**
  ```
  python -m venv .venv
  .venv\Scripts\python -m pip install -r requirements-dev.txt      (Linux/macOS: .venv/bin/python)
  .venv\Scripts\python -m pytest -q tests
  ```

The suite needs no game install and no internet: game tables are replaced by small synthetic
tables and a synthetic CASC archive built inside the tests (`tests/casc_fixture.py`), and the
item layout data in `tests/item_fixture.py`.

## What the tests cover
- Save format: parse / write round trips of every fixture save (whole file byte-identical),
  checksum, header, attributes, skills, quests, waypoints, mercenary header.
- Items: every game-written item in the fixture saves re-encodes bit-identically; item
  generation (uniques, sets, runewords, magic / rare / crafted, charms, sockets, base bonuses),
  property edits, moves, equipment / belt / mercenary rules.
- Save pipeline: staging, refusal while `D2R.exe` is running, refusal when the file changed on
  disk, verified zip backup, atomic write with read-back and rollback, rename.
- Game data: CASC reading, table extraction, cache keys, DC6 / sprite decoders (synthetic data).
- Web UI: every page and form, CSRF tokens, escaping.
- Security (`tests/test_security.py`): loopback-only binding and no debug mode, Host-header
  (DNS-rebinding) check, CSRF and cross-origin refusal, security headers and cookie flags,
  request size limit, path traversal on every file route, no shell / eval / pickle use, and that
  the package contains no private or game files.

## D2RMM Edition regression tests

All 240 original upstream tests have been retained.
The D2RMM Edition adds 88 automated regression tests.

| Test module | Tests |
|---|---:|
| Original upstream test suite | 240 |
| `tests/test_expanded_grids.py` | 45 |
| `tests/test_expanded_web.py` | 43 |
| **Total** | **328** |

### Storage layout tests

`tests/test_expanded_grids.py` covers:

- Default vanilla storage dimensions.
- Expanded inventory, personal stash and Horadric Cube dimensions.
- All eight combinations of storage expansion settings.
- Independent storage layout instances.
- Item placement, movement and storage boundaries.
- Storage capacity and free-slot detection.
- Binary item serialization and round-trip integrity.
- Storage layout mismatch detection.
- Independent save-time storage layout validation.

### Web application tests

`tests/test_expanded_web.py` covers:

- Storage configuration through the Setup page.
- Persistence of storage settings.
- Dynamic storage grid rendering.
- Dynamic coordinate limits in item editing forms.
- Item operations with expanded storage layouts.
- Detection of incorrectly configured storage dimensions.
- Refusal of item modification when a mismatch is detected.
- Refusal of unsafe saves.
- Recovery after correcting the storage configuration.
- Preservation of staged and on-disk character data when
  an operation is refused.

### Running only the D2RMM tests

Windows PowerShell:

    .\.venv\Scripts\python.exe -m pytest -v tests/test_expanded_grids.py tests/test_expanded_web.py

Expected result: 88 passed.

### Running the complete regression suite

    .\.venv\Scripts\python.exe -m pytest -q

Expected result: 328 passed.

The complete suite was successfully executed on Windows
with Python 3.12 before preparation of the public release.

## Test data
| File | Origin | License |
|---|---|---|
| `tests/fixtures/*_v105.d2s` | [halbu](https://github.com/feored/halbu) `assets/test/` | MIT, (c) 2023 feor - `tests/fixtures/LICENSE-halbu` |
| `tests/fixtures/d2s-rs/*.d2s` | [d2s-rs](https://github.com/ResurrectedTrader/d2s-rs) `tests/resources/105`, commit 435ea1c3 | MIT, (c) 2026 ResurrectedTrader - `tests/fixtures/d2s-rs/LICENSE` |
| `hero_editor/vendor/horadric/data/template.d2s` | [d2r-horadric-tools](https://github.com/crabsmadethis/d2r-horadric-tools) | MIT |
| `tests/item_fixture.py` | factual item layout values (sizes, stat bit widths, item types) needed to decode the fixture saves | see THIRD_PARTY_LICENSES.md |

No real player characters and no Blizzard game files are part of the repository.

## In-game status
Character sheet, quests, waypoints, difficulty, white items, potions and quest items have been
loaded and checked in D2R 3.3. Generated magic / rare / set / unique / runeword items are encoded
exactly like game-written items (proven by the round-trip tests), but new combinations should be
checked in game on a backed-up offline character. Please report anything the game rejects.

## Manual check before a release
1. Fresh extract of the release zip, `run.bat` on Windows 10/11 with Python 3.11+.
2. Setup with the real game folder; *Extract game art now*; Ctrl+F5.
3. Edit a **copy** of an offline character: stats, a skill, a waypoint, create an item; Save.
4. Load it in game (offline), check, then restore the backup zip once to confirm restoring works.

## D2RMM Edition acceptance testing

Manual acceptance testing (FAT) was completed using a dedicated
offline test character and an isolated editor workspace.

| ID | Test | Result |
|---|---|---|
| FAT-01 | Default settings, expanded storage configuration and persistence | PASS |
| FAT-02 | Dynamic storage grids, coordinate limits and item placement | PASS |
| FAT-03 | Storage mismatch detection, save refusal and recovery | PASS |
| FAT-04 | Editor-to-game and game-to-editor save round-trip | PASS |
| FAT-05 | Offline editor and game operation | PASS |

**Overall result: 5/5 PASS.**

The in-game test included items placed at the outermost valid
coordinates of the expanded storage grids:

| Storage | Dimensions | Last valid coordinate (x, y) |
|---|---:|---:|
| Inventory | 13 x 8 | (12, 7) |
| Personal Stash | 16 x 13 | (15, 12) |
| Horadric Cube | 6 x 4 | (5, 3) |

Coordinates are zero-based.

The edited character was successfully loaded in Diablo II:
Resurrected. After saving and exiting the game, the character
was reopened in the editor.

Testing was performed on Windows with Python 3.12.

### Validation scope

These results apply to the implemented storage dimensions and
the tested game configuration. They do not establish compatibility
with every D2RMM mod or arbitrary custom storage dimensions.

Final storage layout validation requires available item tables
and a successfully decoded item list. Otherwise, the original
editor's save safety rules apply.

The automated suite does not require the game or internet access
once its Python dependencies have been installed.

Always use backed-up offline characters for manual testing.
