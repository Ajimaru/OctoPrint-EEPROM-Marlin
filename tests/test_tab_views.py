"""Editor and backup list share the tab, exactly one of them is on screen."""

import re
from pathlib import Path

import octoprint_eeprom_marlin

TEMPLATE = (
    Path(octoprint_eeprom_marlin.__file__).parent / "templates/eeprom_marlin_tab.jinja2"
)


def opening_tag(element_id):
    """Return the opening tag of the element with this id."""
    markup = TEMPLATE.read_text(encoding="utf-8")
    return re.search(rf'<div id="{element_id}"(?:\s+[\w-]+="[^"]*")*>', markup)[0]


def test_backup_open_alone_decides_which_view_is_visible():
    """The views used to be animated apart from the observable.

    A click during the animation was then lost and showed both views, or none.
    """
    editor, backups = opening_tag("eeprom_tab_data"), opening_tag("eeprom_tab_backup")

    assert "visible: !backup_open() &&" in editor
    assert 'visible: backup_open()"' in backups
    assert "collapse" not in editor + backups
