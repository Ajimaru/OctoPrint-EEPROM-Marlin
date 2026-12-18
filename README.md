<!-- markdownlint-disable MD033 MD041 -->
<p align="center">
  <img src="assets/img/eeprom_marlin.svg" alt="OctoPrint‑EEPROM‑Marlin icon" width="96" />
</p>
<h1 align="center">OctoPrint‑EEPROM‑Marlin</h1>
<!-- markdownlint-enable MD033 MD041 -->

[![License](https://img.shields.io/github/license/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=gnu&logoColor=white)](LICENSE.txt)
[![Python](https://img.shields.io/badge/python-3.9--3.15-blue?style=flat-square&logo=python&logoColor=white)](https://www.python.org)
[![OctoPrint](https://img.shields.io/badge/OctoPrint-1.10.0%2B-blue?style=flat-square&logo=octoprint&logoColor=white)](https://octoprint.org)
[![Release](https://img.shields.io/github/v/release/Ajimaru/OctoPrint-EEPROM-Marlin?sort=semver&style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/releases/latest)
[![Pre-release](https://img.shields.io/github/v/release/Ajimaru/OctoPrint-EEPROM-Marlin?include_prereleases&sort=semver&label=pre-release&style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/releases)
[![Downloads](https://img.shields.io/github/downloads/Ajimaru/OctoPrint-EEPROM-Marlin/total?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/releases)
[![Made with Love](https://img.shields.io/badge/made_with-%E2%9D%A4%EF%B8%8F-ff69b4?style=flat-square)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin)

**Reads, edits and saves the EEPROM settings of Marlin printers right inside OctoPrint.**\
**Steps, feedrates, acceleration, PID and more, with backups you can restore at any time.**

<!-- markdownlint-disable MD033 -->
<p align="center">
  <img src="assets/img/eeprom.png" width="480" alt="EEPROM editor showing the acceleration section">
  <br>
  <em>Editor – every EEPROM section of your Marlin printer, ready to edit</em>
</p>

<br>

<p align="center">
  <img src="assets/img/backups.png" width="480" alt="Backup list with restore, delete and download buttons">
  <br>
  <em>Backups – save, restore, download and upload EEPROM snapshots</em>
</p>

<!-- markdownlint-enable MD033 -->

## Highlights

- 📝 **Edit EEPROM values** – steps, feedrate, acceleration, offsets, PID, endstops, autolevel and more
- 💾 **Save to the printer** – only changed sections are sent, then stored with `M500`
- 🗂️ **Backups** – create, restore, download and upload EEPROM snapshots
- ℹ️ **Firmware info** – name, version, capabilities and optional `M78` print statistics
- 🔐 **Permissions** – separate rights to read, edit and reset the EEPROM

## About this fork

Forked from [ttotty/OctoPrint-EEPROM-Marlin](https://github.com/ttotty/OctoPrint-EEPROM-Marlin) by **Totti**,\
based on the plugin by **Charlie Powell** ([cp2004](https://github.com/cp2004/OctoPrint-EEPROM-Marlin)) and the original by **Anderson Silva**.

> [!NOTE]
> I maintain this fork for my own printer setup with the help of
> AI, and if it helps others, even better. I have tested my changes to the best of my
> knowledge and ability; every change runs through an automated test suite, CI and security scanning
> (CodeQL, secret scanning). Disclosed here per the OctoPrint plugin guidelines. Issues
> and discussions are welcome.

## Installation

In OctoPrint, open **Settings → Plugin Manager → Get More…**, paste this URL
under **… from URL**, click **Install** and restart OctoPrint:

```text
https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/releases/latest/download/OctoPrint-EEPROM-Marlin-latest.zip
```

The link always installs the newest stable release; updates then arrive through
OctoPrint's Software Update. Pre-releases and older versions are on the
[releases page](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/releases).

## Documentation

Configuration, usage and development notes live in the **[wiki](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/wiki)**:

- [Configuration](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/wiki/Configuration) – settings, permissions and requirements
- [User Guide](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/wiki/User-Guide) – loading, editing, saving and backups
- [Development Guide](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/wiki/Development-Guide) – architecture, hooks, API and code reference

## Code of Conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).

## License

AGPL-3.0, like the original project – see [LICENSE.txt](LICENSE.txt).

## Support

- 🐛 [Issues](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/issues) – bug reports and feature requests
- 💬 [Discussions](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/discussions) – questions, ideas and show-and-tell

## 100% Badge Coverage

Every status and quality badge of this project, grouped by topic.

<!-- markdownlint-disable MD033 -->
<details>
<summary>Show all badges</summary>

### 🏗️ Build & Test

[![CI](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-EEPROM-Marlin/ci.yml?branch=master&style=flat-square&label=CI&logo=githubactions&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/actions/workflows/ci.yml?query=branch%3Amaster)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-EEPROM-Marlin/codeql.yml?branch=master&style=flat-square&label=CodeQL&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/actions/workflows/codeql.yml?query=branch%3Amaster)
[![Release](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-EEPROM-Marlin/release.yaml?style=flat-square&label=release&logo=githubactions&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/actions/workflows/release.yaml)
[![Wiki sync](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-EEPROM-Marlin/wiki-sync.yml?branch=master&style=flat-square&label=wiki&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/actions/workflows/wiki-sync.yml?query=branch%3Amaster)

### 🧪 Code Quality

[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-261230?style=flat-square&logo=ruff&logoColor=D7FF64)](https://github.com/astral-sh/ruff)
[![Imports: isort](https://img.shields.io/badge/%20imports-isort-%231674b1?style=flat-square&labelColor=ef8336&logo=python&logoColor=white)](https://pycqa.github.io/isort/)
[![Code style: prettier](https://img.shields.io/badge/code_style-prettier-ff69b4?style=flat-square&logo=prettier&logoColor=white)](https://github.com/prettier/prettier)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?style=flat-square&logo=pre-commit&logoColor=white)](https://pre-commit.com/)
[![Codacy](https://img.shields.io/codacy/grade/35e6858a7ca640468e81a36ad3a96b6a/master?style=flat-square&logo=codacy&logoColor=white)](https://app.codacy.com/gh/Ajimaru/OctoPrint-EEPROM-Marlin/dashboard?branch=master)
[![Coverage](https://img.shields.io/codecov/c/github/Ajimaru/OctoPrint-EEPROM-Marlin/master?style=flat-square&logo=codecov&logoColor=white)](https://app.codecov.io/gh/Ajimaru/OctoPrint-EEPROM-Marlin/tree/master)

### 🔄 Release

[![Versioning: PEP 440](https://img.shields.io/badge/versioning-PEP%20440-blue?style=flat-square&logo=python&logoColor=white)](https://peps.python.org/pep-0440/)
[![Release date](https://img.shields.io/github/release-date/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/releases)
[![Maintenance](https://img.shields.io/maintenance/yes/2026?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/graphs/commit-activity)

### 📊 Activity

[![Open issues](https://img.shields.io/github/issues/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/issues?q=is%3Aissue%20state%3Aopen)
[![Closed issues](https://img.shields.io/github/issues-closed-raw/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/issues?q=is%3Aissue%20state%3Aclosed)
[![Open PRs](https://img.shields.io/github/issues-pr/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/pulls?q=is%3Apr%20is%3Aopen)
[![Closed PRs](https://img.shields.io/github/issues-pr-closed/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/pulls?q=is%3Apr%20is%3Aclosed)
[![Last commit](https://img.shields.io/github/last-commit/Ajimaru/OctoPrint-EEPROM-Marlin/master?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/commits/master)
[![Commit activity](https://img.shields.io/github/commit-activity/y/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/graphs/commit-activity)
[![Contributors](https://img.shields.io/github/contributors/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/graphs/contributors)

### 🧾 Metadata

![Code size](https://img.shields.io/github/languages/code-size/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)
[![Security policy](https://img.shields.io/badge/security-policy-blue?style=flat-square&logo=github&logoColor=white)](SECURITY.md)
![Languages](https://img.shields.io/github/languages/count/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)
![Top language](https://img.shields.io/github/languages/top/Ajimaru/OctoPrint-EEPROM-Marlin?style=flat-square&logo=github&logoColor=white)

</details>
<!-- markdownlint-enable MD033 -->

---

![Stars](https://img.shields.io/github/stars/Ajimaru/OctoPrint-EEPROM-Marlin?style=social&logo=github)
![Forks](https://img.shields.io/github/forks/Ajimaru/OctoPrint-EEPROM-Marlin?style=social&logo=github)
![Watchers](https://img.shields.io/github/watchers/Ajimaru/OctoPrint-EEPROM-Marlin?style=social&logo=github)

**Like this plugin?** ⭐ Star the repo and share it with the OctoPrint community!
