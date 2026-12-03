# Technical notes

## Game data read from your install (read-only)
On Setup the editor reads these tables from the game's CASC storage into memory and caches the
derived numbers / names as JSON in `%LOCALAPPDATA%\D2RHeroEditor\cache\<build>\`, keyed by
game build: `experience.txt`, `charstats.txt`, `levels.txt`, `armor.txt`, `weapons.txt`,
`misc.txt`, `itemtypes.txt`, `itemstatcost.txt`, and (optional) `properties.txt`,
`magicprefix.txt`, `magicsuffix.txt`, `rareprefix.txt`, `raresuffix.txt`, `uniqueitems.txt`,
`setitems.txt`, `sets.txt`, `runes.txt`, `gems.txt`, `skills.txt`, `skilldesc.txt`,
`automagic.txt`, `qualityitems.txt` and the English string tables. A missing optional table
only disables the feature that needs it. Without tables the character sheet uses bundled
fallback numbers and the item editor is read-only.

Optional art: skill icons (`data/hd/global/ui/spells/<class>/*skillicon.sprite`), item
graphics (`data/hd/items/items.json` -> `data/hd/global/ui/items/...sprite`) and the classic
character-select portraits (`data/global/ui/frontend/*.dc6`) are decoded to PNG into
`cache\<build>\art\`. Nothing is ever written to the game folder.

## What Save does
1. Refuses if `D2R.exe` is running (Windows `tasklist`); if that check fails, Save is refused.
2. Re-parses the staged file (size, checksum, section markers).
3. **Items:** if the item list changed, the staged list must decode losslessly and re-encode
   exactly; corpse / golem / Warlock follower bytes must be identical to the original; every
   original item must be byte-identical, moved / re-stacked, edited on purpose (same GUID) or
   deleted. Each item edit is also checked when it is made.
4. Only `<save folder>\<Name>.d2s` is accepted as target; refuses if the file changed on disk
   since you opened it. A renamed character must not collide with an existing file.
5. Makes a timestamped, verified zip of the entire save folder in `backups\`.
6. Atomic write (temp file + rename), then read-back: byte-identical + full re-parse, else rollback.

Never written or deleted: `.d2i` shared-stash files, companion `.ma*` / `.map` / `.key` /
`.ctl` files, anything in the game folder.

## How items are kept safe
Every item is read field by field (quality data, affix / unique / set ids, runeword id,
personalized name, defense / durability, quantity, sockets, property lists incl. set and
runeword lists, chronicle data, socketed children) and the reader proves for each item that
encoding those fields gives back the exact original bytes. Untouched items are written from
their original bytes; a move rewrites only the location bits; "set quantity" only the quantity
bits. New and edited items are encoded, read back and compared field by field. If anything in a
character's item list cannot be decoded with certainty (ears, unknown stats or item codes, ...)
the whole item list is read-only and kept verbatim.

## Equipment rules
Slot types from the game tables, class-only items, two-handed weapons (Barbarians may one-hand
1-or-2-handed swords), dual wield only for Barbarian and Assassin (two claws), bows with arrows /
crossbows with bolts, belt capacity and potion / scroll-only belt slots. Mercenary: Act 1 bows,
Act 2 polearms / spears, Act 3 one-handed swords + shields, Act 5 swords; no class items.

## D2RMM Edition architecture

The D2RMM Edition extends the original storage handling without
changing the supported binary save format.

### Storage dimensions

| Storage | Page ID | Vanilla | Expanded |
|---|---:|---:|---:|
| Inventory | 1 | 10 x 4 | 13 x 8 |
| Personal Stash | 5 | 10 x 10 | 16 x 13 |
| Horadric Cube | 4 | 3 x 4 | 6 x 4 |

Coordinates are zero-based. Item location coordinates are encoded
using the existing four-bit X and Y fields.

No changes to the binary item location encoding are required.

### Configuration - config.py

The Settings dataclass contains three independent Boolean options:

- `expanded_inventory`
- `expanded_stash`
- `expanded_cube`

All three default to False and are persisted in settings.json.

Existing configuration files without these options retain the
original vanilla storage dimensions.

All eight combinations of storage settings are supported.

### Storage model - items.py

The original global GRIDS definition retains vanilla dimensions.

The `build_grids()` function creates an independent storage layout
using the selected expansion options.

Each ItemBlock instance receives its own storage layout through
the parsing interface. The supplied layout dictionary is copied
rather than shared between instances.

Storage operations use the instance-specific layout for:

- Occupancy calculation.
- Item boundary and placement validation.
- Free-slot detection.
- Page validation.
- Item creation and movement.

The binary item parser and serializer retain their original
location encoding.

### Web integration - webapp.py

The application constructs storage layouts from the current
Settings instance and passes them to the item parser.

The rendered inventory, personal stash and Horadric Cube use
the configured dimensions.

Storage settings are applied through the Setup page and
persisted across application restarts.

### Dynamic coordinate limits - templates and app.js

The item detail form exposes the configured maximum X and Y
coordinates for each supported storage destination.

JavaScript updates the coordinate input limits whenever the
destination changes.

Existing coordinate values are not silently modified.

Client-side limits improve usability but are not relied upon
as the sole storage validation mechanism.

### Storage layout mismatch detection

ItemBlock provides a read-only `storage_layout_problems()` check.

It validates the position and dimensions of stored items against
the currently configured storage boundaries.

Both complete and partial out-of-bounds placements are detected.

When a mismatch is detected by the web application:

- A diagnostic message identifies the affected storage and item.
- Item editing is blocked.
- Existing item data is not automatically relocated or deleted.
- The user is directed to correct the storage options in Setup.

Correcting the storage configuration allows normal item access
to resume, provided the item list is otherwise readable.

### Save-time safety interlock - workspace.py

Workspace.commit() performs an independent storage layout check
before the original item verification and disk-write pipeline.

The check uses the current storage settings and the staged
character's item list.

When an out-of-bounds placement is detected, Save is refused
before the backup and disk-write operations.

This also protects against a detected layout mismatch when
the item bytes have not been modified.

The original item verification, backup, atomic write and
read-back mechanisms remain in place.

### Validation scope and limitations

Storage layout validation requires available item tables
and a successfully decoded item list.

When these prerequisites are unavailable, the original
editor's save safety rules apply.

The mismatch check detects item boundary violations. It does
not automatically identify installed D2RMM mods, determine
the correct storage dimensions or perform a separate overlap
audit of existing items.

A character that fits within a smaller layout does not prove
that the selected layout matches the installed mods.

The user remains responsible for matching the editor settings
to the actual game configuration.

Arbitrary custom storage dimensions and shared stash editing
are outside the scope of this edition.

### Regression coverage

The D2RMM Edition retains all 240 original automated tests
and adds 88 regression tests covering the storage model,
configuration persistence, web integration and safety interlocks.

See TESTING.md for the automated and manual validation results.

## Code layout
See `MANIFEST.md` (file list with SHA-256). Core: `hero_editor/d2s.py` (save parse / write),
`items.py` (item records and write guards), `itemgen.py` (item generation), `equip.py`
(equipment, belt, mercenary rules), `itemtext.py` (names and property lines), `itemtables.py`,
`rules.py`, `workspace.py` (staging + save pipeline), `gamedata.py` / `gameart.py` / `dc6.py`
(read-only extraction), `webapp.py` + `templates/` + `static/` (UI; no external assets).
