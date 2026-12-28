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

# Capability report of a Marlin 2.1.2.1 printer.
REPORTED = """
    SERIAL_XON_XOFF BINARY_FILE_TRANSFER EEPROM VOLUMETRIC AUTOREPORT_POS
    AUTOREPORT_TEMP PROGRESS PRINT_JOB AUTOLEVEL RUNOUT Z_PROBE LEVELING_DATA
    BUILD_PERCENT SOFTWARE_POWER TOGGLE_LIGHTS CASE_LIGHT_BRIGHTNESS EMERGENCY_PARSER
    HOST_ACTION_COMMANDS PROMPT_SUPPORT SDCARD MULTI_VOLUME REPEAT SD_WRITE
    AUTOREPORT_SD_STATUS LONG_FILENAME LFN_WRITE CUSTOM_FIRMWARE_UPLOAD EXTENDED_M20
    THERMAL_PROTECTION MOTION_MODES ARCS BABYSTEPPING CHAMBER_TEMPERATURE
    COOLER_TEMPERATURE MEATPACK CONFIG_EXPORT
""".split()

# Reported by some builds only.
OPTIONAL = ["PAREN_COMMENTS", "QUOTED_STRINGS", "SPINDLE", "LASER", "EP_BABYSTEP"]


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


def test_reported_capabilities_have_a_link():
    links = capability_links()

    # Marlin always reports PROGRESS as unsupported and has no page about it.
    assert [name for name in REPORTED if name not in links] == ["PROGRESS"]
    assert [name for name in OPTIONAL if name not in links] == []
