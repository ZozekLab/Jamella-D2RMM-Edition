# Changelog

## 1.0.1-d2rmm.1 - 2026-12-03

First D2RMM Edition release by ZozekLab, based on the original
D2R Jamella Editor v1.0.1.

### Added

- Configurable expanded Inventory (13 x 8).
- Configurable expanded Personal Stash (16 x 13).
- Configurable expanded Horadric Cube (6 x 4).
- Independent storage expansion options in Setup.
- Persistent storage layout settings.
- Per-character storage layout handling.
- Dynamic storage grids and item coordinate limits.

### Safety

- Detection of items outside configured storage boundaries.
- Item editing blocked when a storage layout mismatch is detected.
- Additional storage layout validation before saving, when item
  tables are available and the item list can be decoded.
- Vanilla storage layouts remain the default.
- Original backup and save verification mechanisms retained.

### Testing and validation

- All 240 original automated tests retained.
- 88 additional automated regression tests.
- 328 automated tests passed.
- Five-stage manual acceptance test passed.
- Expanded storage layouts verified in the game.
- Game-to-editor save round-trip verified.
- Offline operation verified.

### Compatibility

- Based on upstream D2R Jamella Editor v1.0.1.
- Existing editor functionality retained.
- Supports the specific expanded storage dimensions listed above.
- Does not install or modify D2RMM mods.
- Shared stash editing is not supported.

### Credits

- Original D2R Jamella Editor: scorchmuff1n and contributors.
- D2RMM compatibility extensions: ZozekLab.
- MIT license and all original third-party attributions retained.

## 1.0.1 - 2026-10-22
- 1.0.1: corrected the name spelling to D2R Jamella Editor (two L's) everywhere: app title,
  README and docs, launcher, desktop shortcut, banner / icon art and screenshots.
  The GitHub repository is now `scorchmuff1n/D2R_Jamella_Editor` (the old URL redirects).

## 1.0.0 - 2026-10-22 - first public release
- Public release of D2R Jamella Editor (formerly "D2R Hero Editor").
- **Security hardening:** CSRF token now required on every form post (a post without a session
  was not refused before), cross-origin `Origin` / `Referer` posts refused, Host-header check
  against DNS rebinding, Content-Security-Policy and anti-framing headers, `SameSite=Strict`
  HttpOnly session cookie, 1 MiB request limit. New `tests/test_security.py`.
- Pinned dependencies (`requirements.txt`, `requirements-dev.txt`), checked with pip-audit.
- `run.bat`: finds Python 3.11+ (`py` launcher or `python`), clear message if missing,
  reinstalls packages automatically when `requirements.txt` changes, keeps the window open on errors.
  A friendly message when port 8765 is already in use.
- New original banner and icon art (generated); no third-party artwork included.
- Only redistributable (MIT) test saves are shipped; tests that used a private save now build a
  fresh character from the template.
- New public README (Windows setup, troubleshooting, FAQ), SECURITY.md, CONTRIBUTING.md,
  THIRD_PARTY_LICENSES.md, docs/TECHNICAL.md, screenshots.

## 0.3.5
- Game art paths checked against a real D2R 3.3 install; skill-icon sheets for all 8 classes
  (sprite cell stride fixed); class portraits from the classic character-select art via a new
  pure-Python DC6 decoder, shown in the game's portrait frame; item picture paths follow the
  real layout. Warlock keeps a generated sigil (3.3 has no own Warlock select art).

## 0.3.4
- Renamed to **D2R Jamella Editor** (settings folder `%LOCALAPPDATA%\D2RHeroEditor` kept).
- Class portraits / avatars, magic-writing banner border, gold-brown / black theme with silver.

## 0.3.3
- Hellfire Torch creation (class-skill roll), quick buttons for Torch / Annihilus / Gheed's
  Fortune, unique charms never hidden, fixed-value rows shown as fixed.

## 0.3.2
- Select all / clear all for waypoints and quests; respec like Akara; drop-legal item creation
  (default on) with affix level windows; Charm mode with presets and all skill-tab grand charms;
  skill icons and item graphics from the user's own install; in-game style inventory and tooltips.

## 0.3.1
- Game-legal base bonuses (AutoMagic and StaffMods class skills) for normal / superior items,
  superior rows from QualityItems.txt.

## 0.3.0 (Milestone 3)
- Magic / rare / set / unique / crafted / runeword items, charms, jewels, rings, amulets,
  sockets, equipment and belt, mercenary items, skills tab, rename, tabbed dark UI.

## 0.2.0 (Milestone 2)
- Item list decoding with byte-exact write guards; white items, potions, quest items.

## 0.1.0 (Milestone 1)
- Character sheet, automatic stat / skill points, quests incl. reward flags, waypoints,
  difficulty; staging copies, verified backups and safe atomic saving.
