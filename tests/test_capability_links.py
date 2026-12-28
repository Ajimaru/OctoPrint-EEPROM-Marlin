"""Documentation links of the capabilities on the Firmware Info page."""

import re
from pathlib import Path

import octoprint_eeprom_marlin as plugin_module

SCRIPT = Path(plugin_module.__file__).parent / "static/js/eeprom_marlin.js"

# One page per topic. The options have anchors, G-code and feature pages need none.
DOCS_PAGE = re.compile(
    r"https://marlinfw\.org/docs/"
    r"(gcode/[GM]\d{3}(-[GM]\d{3})?|features/[a-z_]+|settings/[a-z_]+)\.html"
    r"(#[A-Z0-9_]+)?"
)


def capability_links():
    """Read the list from the script. Prettier decides whether the names are quoted."""
    script = SCRIPT.read_text(encoding="utf-8")
    start = script.index("const KNOWN_CAPABILITIES =")
    entries = script[start : script.index("\n};", start)]
    return dict(re.findall(r'^\s*"?([^"\s:]+)"?:\s*"([^"]*)"', entries, re.MULTILINE))


def test_links_open_the_page_of_their_topic():
    links = capability_links()

    assert links
    assert [url for url in links.values() if not DOCS_PAGE.fullmatch(url)] == []


def test_names_match_the_spelling_of_the_firmware():
    names = capability_links().keys()

    assert [name for name in names if not re.fullmatch(r"[A-Z0-9_]+", name)] == []
