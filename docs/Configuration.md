<!-- markdownlint-disable MD033 -->

# Configuration

The settings are under **OctoPrint Settings → Marlin EEPROM Editor**. They take effect the next
time the EEPROM is loaded.

The options are on the **Settings** tab. The **Info** tab links to this wiki and the release
notes and names the original maintainers and contributors.

<img src="../assets/img/settings.png" width="640" alt="Marlin EEPROM Editor settings">

## Settings

| Setting                              | Key           | Default | Description                                                                         |
| ------------------------------------ | ------------- | ------- | ----------------------------------------------------------------------------------- |
| Use M503                             | `use_m503`    | on      | Read the EEPROM with `M503`. Off: fall back to `M501`, for firmware without `M503`. |
| Use custom backup names              | `custom_name` | off     | Ask for a name when creating a backup; otherwise names are generated from the time. |
| Enable viewing printer stats (M78)   | `m78`         | off     | Also send `M78` and show the printer statistics on the Firmware Info page.          |

## Permissions

The plugin adds three permissions; assign them under **Settings → Access Control**.

| Permission   | Allows                                                    | Default groups            |
| ------------ | --------------------------------------------------------- | ------------------------- |
| Read EEPROM  | Viewing the EEPROM values and downloading backups.        | Admins, Users, Read-only  |
| Edit EEPROM  | Editing values, saving them to the printer, backups.      | Admins, Users             |
| Reset EEPROM | Resetting the firmware to factory defaults (`M502`).      | Admins                    |

## Requirements

- A printer running **Marlin** firmware, connected through OctoPrint's serial connection.
  The editor checks the firmware name and shows a hint for other firmware.
- EEPROM support enabled in the firmware (`EEPROM_SETTINGS`), otherwise saved values do not
  survive a restart.

Next: the [User Guide](User-Guide.md) explains loading, editing and backups.
