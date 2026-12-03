# Security policy

## Design
- The editor is a local web app bound to **127.0.0.1** only (port 8765 by default); it is not
  reachable from other computers. Debug mode is off.
- Requests must use the Host `127.0.0.1` or `localhost` (protects against DNS rebinding).
- Every form post needs a per-session CSRF token; posts from other sites (foreign `Origin` /
  `Referer`) are refused. The session cookie is `HttpOnly` and `SameSite=Strict`.
- Responses carry a strict Content-Security-Policy (no external resources), `X-Frame-Options:
  DENY`, `nosniff` and a same-origin referrer policy. Request bodies are limited to 1 MiB.
- Files are only read from the configured save folder (`*.d2s` directly inside it), the
  editor's own data folder and the read-only game install. File names from requests are checked
  against path traversal. The only file written outside the editor's data folder is the
  `<save folder>\<Name>.d2s` you save, after a verified backup.
- No `shell=True`, `eval`, `exec` or `pickle`. The only external program run is Windows
  `tasklist` (argument list, no shell) to check whether `D2R.exe` is running.
- No telemetry, no update checks, no network access by the editor. The only download is the
  one-time `pip install` of the pinned packages in `requirements.txt` by `run.bat`.
- The editor never reads or writes game process memory, never injects into the game and never
  modifies game files.

## D2RMM Edition safety

- Vanilla storage dimensions remain the default.
- Expanded storage options must match the installed D2RMM mods.
- Detected storage boundary violations block item editing.
- An independent storage layout check is performed before saving
  when item tables are available and the item list can be decoded.
- Detected mismatches do not automatically relocate or delete items.
- Original backup and save verification mechanisms remain in place.
- Storage layout validation does not replace independent backups.

## Supported versions
Only the latest release receives fixes.

## Reporting a vulnerability

Please do **not** open a public issue for security problems.

Use GitHub's private vulnerability reporting feature
(**Security -> Advisories -> Report a vulnerability**) on the
D2RMM Edition repository:

https://github.com/ZozekLab/Jamella-D2RMM-Edition

Include the affected version, storage configuration and steps
to reproduce the issue.

Please do not include private save files, credentials, personal
information or unredacted diagnostic logs.

This is a community-maintained project. Reports will be reviewed
as maintainer availability permits.
