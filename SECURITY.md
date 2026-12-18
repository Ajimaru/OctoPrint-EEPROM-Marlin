# Security Policy

## Supported versions

Security fixes are provided for the latest released version. Please make sure
you are running the most recent release before reporting an issue.

## Security model

How the Marlin EEPROM Editor handles printer settings:

- **Permissions.** Reading the EEPROM needs the plugin's *Read EEPROM*
  permission; changing values, creating, restoring and deleting backups need
  *Edit EEPROM*; a factory reset needs *Reset EEPROM*, which is marked dangerous
  and granted to admins only by default. The plugin's API requires a logged-in
  user.
- **Printer writes.** Saving sends the changed settings as Marlin commands and
  stores them with `M500`; a factory reset sends `M502` followed by `M500`. Both
  only run while the printer is connected and not printing.
- **Backups.** Backups are stored as JSON files in the plugin's data folder and
  can be downloaded by users with *Read EEPROM*. Backup names that point outside
  that folder are rejected. Uploaded backups are validated before they are
  restored.
- **No network access, no credentials.** The plugin only talks to the printer
  through OctoPrint's connection.

## Reporting a vulnerability

**Please do not open a public GitHub issue for security vulnerabilities.**

Report it privately through GitHub's
[private vulnerability reporting](https://github.com/Ajimaru/OctoPrint-EEPROM-Marlin/security/advisories/new)
or by email to **ajimaru_gdr [at] pm [dot] me**. Include:

- A description of the vulnerability and its potential impact.
- Steps to reproduce or a proof-of-concept (if safe to share).
- Any suggested mitigations you are aware of.

You will receive an acknowledgement of your report, followed by a status update
once it has been reviewed. If the issue is confirmed, a patch and coordinated
disclosure will follow as quickly as possible.

## Scope

Issues in scope for this project:

- Authentication or authorization bypasses in the plugin's API endpoints.
- Arbitrary file read, write or deletion via backup names, uploads or settings.
- Commands sent to the printer beyond the EEPROM settings being saved, restored
  or reset.
- Denial of service caused by the plugin's parsing or backup handling.

Out of scope:

- Vulnerabilities in OctoPrint itself — please report those to the
  [OctoPrint project](https://github.com/OctoPrint/OctoPrint/security).
- Vulnerabilities in the Marlin firmware — please report those to the
  [Marlin project](https://github.com/MarlinFirmware/Marlin).
- Issues that require physical access to the OctoPrint host.
