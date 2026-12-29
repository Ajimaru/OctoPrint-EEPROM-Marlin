# Development Guide

How the Marlin EEPROM Editor is built and how to work on it. Function-level documentation
generated from the docstrings and JSDoc comments is on the [Code Reference][code-reference]
page.

## Setup

```bash
git clone https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin.git
cd OctoPrint-EEPROM-Marlin
python -m venv .venv && source .venv/bin/activate
pip install "OctoPrint>=1.11" pytest pre-commit
pip install --no-build-isolation -e .   # setup.py needs OctoPrint's setuptools
pre-commit install

pytest
pre-commit run --all-files
```

`pre-commit run --all-files` reports `don't commit to branch` as **Failed** while `main`,
`master`, `dev` or `testing` is checked out: the `no-commit-to-branch` hook blocks direct
commits to those branches on purpose. Work on a feature branch, or skip that hook for a
one-off check: `SKIP=no-commit-to-branch pre-commit run --all-files`.

Python lines are limited to 90 characters, comments, docstrings and strings included
(`ruff.toml`, `.flake8` and `.editorconfig` agree). The `ruff-check` hook and CI reject
longer lines, and `ruff format` does not wrap comments or strings, so break those by hand:
long strings by implicit concatenation, long dict values in parentheses. `# noqa: E501` is
only for what cannot be broken, such as URLs, long regexes or hex test data.

Every module, public class, function and method needs a docstring, and every named
JavaScript function, class and method a JSDoc block: they are what the
[Code Reference][code-reference] shows. The `check-code-docs` hook and CI reject code
without them; anonymous callbacks passed as object properties (`success:`, `read:`, ...)
are exempt. Check the whole plugin with `python .github/scripts/check_code_docs.py`.

CI runs the tests on OctoPrint 1.x and 2.x with every supported Python version (3.9–3.15).
The bundled virtual printer emulates a Marlin EEPROM, so the editor can be tried without
hardware: enable the virtual printer, connect to `VIRTUAL` and open the tab.

## Project layout

| Path                                          | Responsibility                                                          |
| --------------------------------------------- | ----------------------------------------------------------------------- |
| `octoprint_eeprom_marlin/__init__.py`         | Plugin: hooks, permissions, settings, push messages, backup download.    |
| `octoprint_eeprom_marlin/api.py`              | SimpleAPI commands: load, save, reset, backup, restore, delete, upload.  |
| `octoprint_eeprom_marlin/parser.py`           | Parses the firmware's EEPROM and statistics lines.                       |
| `octoprint_eeprom_marlin/data.py`             | EEPROM sections and their fields, firmware info and statistics.          |
| `octoprint_eeprom_marlin/backup.py`           | Backup files and their metadata in the plugin's data folder.             |
| `octoprint_eeprom_marlin/util.py`             | Builds G-code from edited values, converts backup data.                  |
| `octoprint_eeprom_marlin/settings.py`         | Default settings.                                                        |
| `octoprint_eeprom_marlin/contributors.py`     | Contributor list shown in the settings dialog.                           |
| `octoprint_eeprom_marlin/static/js/`          | View model of the editor tab.                                            |
| `octoprint_eeprom_marlin/templates/`          | Tab, settings, overlays (not connected, not Marlin, locked) and backup views. |
| `tests/`                                      | pytest suite: parser, data model, backups; sample `M503` outputs. `tests/js`: view model, `node --test tests/js/*.test.js`. |
| `translations/`                               | Babel catalogs (see `translations/README.txt`).                          |

## Architecture

```mermaid
flowchart LR
    subgraph OctoPrint
        comm["Serial communication"]
    end
    subgraph Plugin
        hooks["Hooks<br/>firmware_info · firmware_capability<br/>gcode sending · gcode received"]
        parser["parser.py"]
        model["data.py<br/>EEPROM · firmware info · stats"]
        api["api.py<br/>SimpleAPI"]
        backup["backup.py"]
    end
    vm["Editor tab"]
    comm --> hooks
    hooks -- "M501/M503 answer lines" --> parser --> model
    model -- "push: load" --> vm
    vm -- "commands" --> api
    api -- "G-code + M500" --> comm
    api <--> backup
```

- **Firmware detection:** `octoprint.comm.protocol.firmware.info` tells whether the printer runs
  Marlin; on connect the plugin sends `M503` (or `M501`) and optionally `M78`.
- **Collecting:** `octoprint.comm.protocol.gcode.sending` notices `M501`/`M503` and switches
  collection on; `octoprint.comm.protocol.gcode.received` feeds every line to the parser until
  the answer is complete, then pushes the result.
- **Capabilities:** `octoprint.comm.protocol.firmware.capabilities` records the reported
  capabilities for the Firmware Info page.
- **Saving:** `util.construct_command` turns each changed section into its G-code (for example
  `M92`, `M203`, `M201`, `M301`), followed by `M500`.
- **Debugging without a printer:** the `@EEPROM_DEBUG` and `@EEPROM_STATS_DEBUG` commands
  switch collection on manually, so a test file with recorded firmware output can be sent
  through the parser.

## API

SimpleAPI under `/api/plugin/eeprom_marlin`; requests need an authenticated session or API key.

| Command          | Fields        | Description                                                          |
| ---------------- | ------------- | -------------------------------------------------------------------- |
| `load`           | —             | Read the EEPROM (`M503` or `M501`, plus `M78` if enabled).           |
| `save`           | `eeprom_data` | Send the changed sections and `M500`.                                |
| `reset`          | —             | `M502`, `M500`, then read the EEPROM again.                          |
| `backup`         | optional name | Store the current values as a backup.                                |
| `restore`        | `name`        | Write a backup to the printer (`409` if the printer is not ready).   |
| `delete`         | `name`        | Delete a backup.                                                     |
| `upload_restore` | `data`        | Validate an uploaded backup and write it to the printer.             |

`GET /api/plugin/eeprom_marlin` returns firmware info, statistics, EEPROM values and the backup
list. `GET /plugin/eeprom_marlin/download/<name>` downloads a backup as JSON (Read EEPROM
permission).

Push messages (`onDataUpdaterPluginMessage`, plugin id `eeprom_marlin`) carry
`{"type": ..., "data": ...}` with the types `load`, `locked` and `unlocked`.

## Translations

English and German are included; the interface follows OctoPrint's language setting.

- Templates mark text with `{{ _("…") }}`, the JavaScript with `gettext()`. Sentences with
  values use placeholders, `_.sprintf(gettext("… %(name)s …"), {name: …})`, never concatenated
  pieces. In templates a literal `%` is written `%%`.
- `gettext` only exists once OctoPrint has started: call it inside functions or getters, never
  while a script loads.
- Field labels in `data.py` are marked with `N_()` and translated where the template renders
  them.
- Messages the server sends (API errors) stay English.
- Strings OctoPrint itself translates (Save, Cancel, …) take OctoPrint's German wording. All
  catalogs are merged at runtime, so a different translation would also change OctoPrint's own
  interface.
- The catalogs are `translations/messages.pot` and
  `translations/<locale>/LC_MESSAGES/messages.po` with its compiled `.mo`. Both files are copied
  to `octoprint_eeprom_marlin/translations/`: templates read the `.mo`, the JavaScript strings
  come from the `.po`. `translations/README.txt` has the pybabel commands.
- The Translations job of the CI workflow fails when `messages.pot` or a catalog no longer
  matches the sources.

## Releases

The version is set statically in `setup.py`. Pushing a tag that matches it runs `release.yaml`,
which builds wheel, sdist and the plugin zip and creates a draft release; publish it by hand.
Tags with `a`, `b`, `rc` or `dev` become pre-releases.

## Documentation and wiki sync

`docs/` is the source of this wiki: every `docs/*.md` file is a wiki page and the filename is
the page name. The `wiki-sync` workflow copies them to the wiki on every push to the release
or the development branch that touches the docs, the screenshots or the code, and regenerates
the [Code Reference][code-reference] from the docstrings and JSDoc comments,
leaving out the `test/` and `tests/` folders. Edits made directly in the wiki are
overwritten by the next sync; change the file under `docs/` instead, and link another page as
`Page.md`: the sync turns that into a wiki link. `Home`, `_Sidebar` and `_Footer` live only
in the wiki. Preview the generated pages locally with:

```bash
python .github/scripts/build_wiki.py /tmp/wiki-preview
```

[code-reference]: https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/wiki/Code-Reference
