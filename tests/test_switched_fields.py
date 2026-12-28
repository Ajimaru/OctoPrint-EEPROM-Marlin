"""IDs and labels of the fields that repeat per list entry, e.g. per extruder."""

import re
from html.parser import HTMLParser
from pathlib import Path

import jinja2

import octoprint_eeprom_marlin as plugin_module
from octoprint_eeprom_marlin.data import ALL_DATA_STRUCTURE

TEMPLATES = Path(plugin_module.__file__).parent / "templates"
LABEL_FOR = re.compile(r"attr: \{'for': (.+?)\}")
INPUT_ID = re.compile(r"attr: \{id: (.+?)\}")


class FieldCollector(HTMLParser):
    """Collects the ID expressions of labels and inputs, and all fixed IDs."""

    def __init__(self):
        super().__init__()
        self.label_for = []
        self.input_ids = []
        self.fixed_ids = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        binding = attrs.get("data-bind", "")
        if "id" in attrs:
            self.fixed_ids.append(attrs["id"])
        if tag == "label":
            self.label_for += LABEL_FOR.findall(binding)
        elif tag == "input":
            self.input_ids += INPUT_ID.findall(binding)


def render_fields():
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATES)),
        extensions=["jinja2.ext.i18n"],
        autoescape=True,
    )
    env.install_null_translations()
    fields = FieldCollector()
    fields.feed(
        env.get_template("sub/tab-content.jinja2").render(
            plugin_eeprom_marlin_DATA_STRUCTURE=ALL_DATA_STRUCTURE
        )
    )
    return fields


def test_labels_of_list_fields_point_to_their_own_input():
    fields = render_fields()

    expected = [
        f"'eeprom-{name}-{switch}-{key}-' + $index()"
        for name, section in ALL_DATA_STRUCTURE.items()
        for switch in section.get("switches", [])
        for key in section["params"]
    ]
    assert expected
    assert sorted(fields.input_ids) == sorted(expected)
    assert fields.label_for == fields.input_ids


def test_ids_are_unique():
    fields = render_fields()

    assert len(set(fields.input_ids)) == len(fields.input_ids)
    assert len(set(fields.fixed_ids)) == len(fields.fixed_ids)
