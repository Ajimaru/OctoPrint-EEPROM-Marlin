<!-- markdownlint-disable MD033 -->

# User Guide

The Marlin EEPROM Editor shows the settings stored in your printer's EEPROM, lets you change
them and writes them back, and keeps backups. Settings are described on the
[Configuration](Configuration.md) page.

The interface follows OctoPrint's language setting; English and German are included.

## How it works

```mermaid
sequenceDiagram
    participant UI as EEPROM tab
    participant P as Plugin
    participant F as Marlin firmware
    Note over P,F: on connect (Marlin detected)
    P->>F: M503 (or M501), optionally M78
    F-->>P: M92, M203, M201, M204, M301, … lines
    P->>P: parse into sections
    P-->>UI: push "load" with values and firmware info
    UI->>P: save (changed values)
    P->>F: one G-code per changed section
    P->>F: M500 (store to EEPROM)
```

The plugin collects the firmware's answer while it streams in, groups the values into
sections and sends them to the tab. When you save, only the sections you changed are sent as
G-code, followed by `M500` to store them permanently.

## The editor

<img src="../assets/img/eeprom.png" width="588" alt="EEPROM editor showing the acceleration section">

The sidebar lists the sections the firmware reported: Steps, Feedrate, Acceleration, Offsets,
PID, Delta, Endstop, Material, Autolevel, Linear Advance and Advanced. Sections your firmware
does not report stay hidden. Each section links to the matching page of the Marlin
documentation.

- **Load** reads the EEPROM again; this also happens automatically when the printer connects.
- **Save** writes the changed values to the printer and stores them with `M500`. The button is
  highlighted while there are unsaved changes.
- **Reset** restores the firmware's factory defaults (`M502`), stores them (`M500`) and
  reloads the values, after confirmation.

While the printer is busy (printing), the editor is locked; loading and saving need an idle,
connected printer.

## Firmware Info

<img src="../assets/img/firmware-info.png" width="588" alt="Firmware Info page with name, protocol version and capabilities">

Shows the firmware name and version, the capabilities Marlin reported (with links to the
documentation) and, with **M78** enabled, the printer statistics: number of prints, finished
and failed prints, total and longest print time and filament used.

## Backups

<img src="../assets/img/backups.png" width="588" alt="Backup list with restore, delete and download buttons">

Click **Backup** to switch to the backup list:

- **New backup** saves the current EEPROM values, with a generated name or one you enter.
- **Restore** writes a backup's values to the printer and stores them with `M500`.
- **Download** saves a backup as a JSON file; **Upload backup** restores such a file.
- **Delete** removes a backup.

Backups are stored in the plugin's data folder.

## Troubleshooting

### The editor stays empty

Make sure the printer is connected and runs Marlin. If your firmware does not support `M503`,
switch **Use M503** off so the plugin uses `M501`. Check that EEPROM support is compiled into
the firmware.

### Values do not stick after a restart

Saving sends `M500`; if the firmware was built without `EEPROM_SETTINGS`, the values only last
until the next reset.
