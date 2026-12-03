# Contributing

Thanks for helping! Bug reports, test results from the game and pull requests are welcome.

- **Bugs:** open an issue with the editor version (bottom bar), Windows version, what you did
  and what happened. Copy the console window text if there is an error. Do not attach save files
  of characters you do not want to share publicly.
- **Pull requests:** keep changes focused, add or update tests in `tests/`, and run
  `python -m pytest -q tests` (or `run_tests.bat`) before submitting. Python 3.11+; no new
  runtime dependencies without discussion.
- **Do not add** Blizzard game files, extracted game data or art, real players' characters,
  or code under incompatible licenses. Test saves must be synthetic or under a license that
  allows redistribution (see `TESTING.md`).
- **Scope:** offline / single-player save editing only. Features for online play, trading,
  memory editing, injection, anti-cheat bypass or gameplay automation will not be accepted.
- By contributing you agree that your contribution is licensed under the MIT License.

## D2RMM Edition contributions

The D2RMM Edition is maintained by ZozekLab and is based on
D2R Jamella Editor v1.0.1.

Please report issues specific to this edition at:

https://github.com/ZozekLab/Jamella-D2RMM-Edition/issues

### Reporting storage-related issues

Please include:

- D2RMM Edition version.
- Diablo II: Resurrected version.
- Windows and Python versions.
- Installed storage expansion mods and their versions.
- Enabled expanded storage options in the editor.
- Expected and actual storage dimensions.
- Steps to reproduce the issue.
- Relevant error messages.

Remove personal information, private paths, credentials and other
sensitive data from logs and screenshots before submitting them.

Security vulnerabilities must be reported privately as described
in SECURITY.md.

### Development guidelines

- Preserve vanilla storage compatibility.
- Keep storage layout configuration independent between instances.
- Do not change the binary save format without documented justification.
- Preserve the original backup and save verification mechanisms.
- Add regression tests for new features and bug fixes.
- Run the complete automated test suite before submitting changes.
- Use backed-up offline test characters for in-game validation.
- Preserve original copyright notices and third-party attributions.

The initial D2RMM Edition release contains 328 automated tests:
240 original upstream tests and 88 additional regression tests.

See TESTING.md and docs/TECHNICAL.md for further details.

### Upstream project

Original D2R Jamella Editor:
https://github.com/scorchmuff1n/D2R_Jamella_Editor

D2RMM compatibility extensions: ZozekLab.
