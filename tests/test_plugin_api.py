"""Plugin hooks and API commands, run against the real data, parser and backup modules."""

# pylint: disable=protected-access,redefined-outer-name

import inspect
import json
from unittest import mock

import flask
import pytest
from werkzeug.exceptions import Conflict, Forbidden, NotFound

import octoprint_eeprom_marlin as plugin_module
from octoprint_eeprom_marlin import api
from octoprint_eeprom_marlin.backup import BackupMissingError

M503_RESPONSE = [
    "echo:; Steps per unit:",
    "echo: M92 X80.0 Y80.0 Z800.0 E90.0",
    "echo:; Maximum feedrates (units/s):",
    "echo: M203 X400.0 Y400.0 Z5.0 E25.0",
    "echo:; Home offset:",
    "echo: M206 X0.0 Y0.0 Z0.0",
    "echo:; Linear Advance:",
    "echo:  M900 T0 K1.50",
    "echo:  M900 T1 K1.50",
]
STATS_RESPONSE = [
    "Stats: Prints: 1500, Finished: 1489, Failed: 194",
    "Stats: Total time: 153d 23h 16m 42s, Longest job: 14d 7h 43m 9s",
    "Stats: Filament used: 29846.78m",
]


class FakeSettings:
    def __init__(self, **values):
        self.values = {"use_m503": True, "m78": False, **values}

    def get(self, path, *args, **kwargs):
        return self.values.get(path[0])

    def get_boolean(self, path, *args, **kwargs):
        return bool(self.values.get(path[0]))


class FakePrinter:
    def __init__(self, ready=True):
        self.ready = ready
        self.sent = []

    def is_ready(self):
        return self.ready

    def commands(self, commands, *args, **kwargs):
        if isinstance(commands, str):
            commands = [commands]
        self.sent.extend(commands)


@pytest.fixture
def plugin(tmp_path):
    instance = plugin_module.EEPROMMarlinPlugin()
    instance._logger = mock.Mock()
    instance._settings = FakeSettings()
    instance._printer = FakePrinter()
    instance._plugin_manager = mock.Mock()
    instance._plugin_version = "1.2.3"
    instance._data_folder = str(tmp_path / "data")
    instance.initialize()
    return instance


@pytest.fixture
def app():
    flask_app = flask.Flask(__name__)
    with flask_app.test_request_context():
        yield flask_app


@pytest.fixture
def allowed():
    with mock.patch.object(api, "Permissions") as permissions:
        yield permissions


def receive(plugin, lines):
    for line in lines:
        assert plugin.comm_protocol_gcode_received(None, line) == line


def load_eeprom(plugin):
    plugin.comm_protocol_gcode_sending(None, "sending", "M503", None, "M503")
    receive(plugin, [*M503_RESPONSE, "ok"])


def sent_messages(plugin):
    return [c.args[1] for c in plugin._plugin_manager.send_plugin_message.call_args_list]


def body(response):
    return json.loads(response.get_data(as_text=True))


# --- plugin hooks -------------------------------------------------------------------


def test_marlin_firmware_triggers_one_eeprom_read(plugin):
    plugin._settings.values.update(use_m503=False, m78=True)

    plugin.comm_protocol_firmware_info(None, "Marlin 2.1.2", {"MACHINE_TYPE": "Ender"})
    plugin.comm_protocol_firmware_info(None, "Marlin 2.1.2", {})

    assert plugin._printer.sent == ["M501", "M78"]
    info = plugin._firmware_info.to_dict()
    assert info["is_marlin"] is True
    assert info["name"] == "Marlin 2.1.2"


def test_other_firmware_is_not_queried(plugin):
    plugin.comm_protocol_firmware_info(None, "Prusa-Firmware 3.13", {})

    assert plugin._printer.sent == []
    assert plugin._firmware_info.to_dict()["is_marlin"] is False


def test_firmware_capabilities_are_recorded(plugin):
    plugin.comm_protocol_firmware_cap(None, "EEPROM", True, {"EEPROM": True})

    assert plugin._firmware_info.to_dict()["capabilities"] == {"EEPROM": True}


def test_firmware_details_leave_out_the_capabilities(plugin):
    # OctoPrint 2 repeats the capabilities here, OctoPrint 1 does not.
    details = {"PROTOCOL_VERSION": "1.0", "MACHINE_TYPE": "Ender"}
    repeated = {"Cap:EEPROM": "1", "Cap:AUTOLEVEL": "0"}

    plugin.comm_protocol_firmware_info(None, "Marlin 2.1.2", details)
    assert plugin._firmware_info.to_dict()["additional"] == details

    plugin.comm_protocol_firmware_info(None, "Marlin 2.1.2", {**details, **repeated})
    assert plugin._firmware_info.to_dict()["additional"] == details


def test_firmware_details_keep_one_order(plugin):
    # The API sorts the names, a message to the UI keeps the order of the dict.
    details = {"SOURCE_CODE_URL": "example.com", "PROTOCOL_VERSION": "1.0", "UUID": "0"}

    plugin.comm_protocol_firmware_info(None, "Marlin 2.1.2", details)

    additional = plugin._firmware_info.to_dict()["additional"]
    assert list(additional) == ["PROTOCOL_VERSION", "SOURCE_CODE_URL", "UUID"]


def test_eeprom_response_is_parsed_and_sent_to_the_ui(plugin):
    load_eeprom(plugin)

    assert plugin.collecting_eeprom is False
    message = sent_messages(plugin)[-1]
    assert message["type"] == "load"
    eeprom = message["data"]["eeprom"]
    assert eeprom["steps"]["params"] == {"X": 80.0, "Y": 80.0, "Z": 800.0, "E": 90.0}
    assert eeprom["feedrate"]["params"]["E"] == 25.0


def test_stats_response_is_parsed(plugin):
    plugin.comm_protocol_gcode_sending(None, "sending", "M78", None, "M78")
    assert plugin.collecting_stats is True

    receive(plugin, [*STATS_RESPONSE, "ok"])

    stats = sent_messages(plugin)[-1]["data"]["stats"]
    assert stats["prints"] == "1500"
    assert stats["failed"] == "194"
    assert plugin.collecting_stats is False


def test_locked_printer_stops_collection(plugin):
    plugin.collecting_eeprom = plugin.collecting_stats = True

    receive(plugin, ["echo:Printer locked! (Unlock with M511 or LCD)"])

    assert sent_messages(plugin) == [{"type": "locked", "data": {}}]
    assert plugin._firmware_info.locked is True
    assert plugin.collecting_eeprom is plugin.collecting_stats is False


def test_debug_at_commands_start_collection(plugin):
    plugin.comm_protocol_atcommand_sending(None, "queuing", "eeprom_debug", "")
    assert plugin.collecting_eeprom is True

    plugin.comm_protocol_atcommand_sending(None, "queuing", "EEPROM_STATS_DEBUG", "")
    assert plugin.collecting_stats is True


def test_ui_registration(plugin):
    assert plugin.get_assets()["js"] == ["js/eeprom_marlin.js", "js/settings_help.js"]
    assert "css/eeprom_marlin.css" in plugin.get_assets()["css"]
    assert [c["type"] for c in plugin.get_template_configs()] == ["tab", "settings"]
    assert plugin.is_template_autoescaped() is True

    template_vars = plugin.get_template_vars()
    assert template_vars["version"] == "1.2.3"
    assert "steps" in template_vars["DATA_STRUCTURE"]
    assert template_vars["CONTRIBUTORS"]
    assert all("url" in c for c in template_vars["CONTRIBUTORS"])


def test_settings_api_and_permissions_metadata(plugin):
    assert plugin.get_settings_defaults() == {
        "use_m503": True,
        "custom_name": False,
        "m78": False,
    }
    assert set(plugin.get_api_commands()) == {
        "load",
        "save",
        "backup",
        "restore",
        "delete",
        "reset",
        "upload_restore",
    }
    assert plugin.is_api_adminonly() is False
    assert plugin.is_api_protected() is True
    assert plugin.is_blueprint_csrf_protected() is True

    permissions = {p["key"]: p for p in plugin.get_additional_permissions()}
    assert set(permissions) == {"READ", "EDIT", "RESET"}
    assert permissions["RESET"]["dangerous"] is True


def test_update_information_uses_the_fork(plugin):
    info = plugin.get_update_information()["eeprom_marlin_ajimaru"]

    assert (info["user"], info["repo"]) == ("Ajimaru", "OctoPrint-EEPROM-Marlin")
    assert info["current"] == "1.2.3"
    assert info["prerelease_branches"][0]["branch"] != info["stable_branch"]["branch"]


def test_plugin_load_registers_all_hooks():
    plugin_module.__plugin_load__()

    hooks = plugin_module.__plugin_hooks__
    assert isinstance(
        plugin_module.__plugin_implementation__, plugin_module.EEPROMMarlinPlugin
    )
    assert {
        "octoprint.plugin.softwareupdate.check_config",
        "octoprint.comm.protocol.firmware.info",
        "octoprint.comm.protocol.firmware.capabilities",
        "octoprint.comm.protocol.gcode.received",
        "octoprint.comm.protocol.gcode.sending",
        "octoprint.comm.protocol.atcommand.sending",
        "octoprint.access.permissions",
    } == set(hooks)


def test_download_backup(plugin, app):
    download = inspect.unwrap(plugin_module.EEPROMMarlinPlugin.download_backup)
    plugin._backup_handler.create_backup("before-update", plugin._eeprom_data.to_dict())

    response = download(plugin, "before-update")

    assert response.mimetype == "text/plain"
    assert 'filename="before-update.json"' in response.headers["Content-Disposition"]
    assert body(response)["name"] == "before-update"

    with pytest.raises(NotFound):
        download(plugin, "missing")


# --- API commands -------------------------------------------------------------------


def test_load_sends_the_read_commands(plugin, app, allowed):
    plugin._settings.values.update(use_m503=False, m78=True)
    plugin._firmware_info.locked = True

    plugin.on_api_command("load", {})

    assert plugin._printer.sent == ["M115", "M501", "M78"]
    assert plugin._firmware_info.locked is False


def test_load_waits_for_a_ready_printer(plugin, app, allowed):
    plugin._printer.ready = False

    plugin.on_api_command("load", {})

    assert plugin._printer.sent == []


def test_save_sends_only_changed_values(plugin, app, allowed):
    load_eeprom(plugin)
    eeprom = plugin._eeprom_data.to_list()
    for entry in eeprom:
        if entry["name"] == "steps":
            entry["params"]["X"] = 100.0

    plugin.on_api_command("save", {"eeprom_data": eeprom})

    assert plugin._printer.sent == ["M92 X100.0 Y80.0 Z800.0 E90.0", "M500"]


def test_save_without_changes_sends_nothing(plugin, app, allowed):
    load_eeprom(plugin)

    plugin.on_api_command("save", {"eeprom_data": plugin._eeprom_data.to_list()})

    assert plugin._printer.sent == []


def test_reset_restores_factory_defaults(plugin, app, allowed):
    plugin.on_api_command("reset", {})

    assert plugin._printer.sent == ["M502", "M500", "M503"]


@pytest.mark.parametrize(
    ("name", "expected_prefix"),
    [(None, "eeprom_backup-"), ("My backup", "My-backup"), ("!!!", "eeprom_backup-")],
)
def test_backup_names(plugin, app, allowed, name, expected_prefix):
    response = plugin.on_api_command("backup", {"name": name})

    assert body(response) == {"success": True, "error": ""}
    names = [b["name"] for b in plugin._backup_handler.get_backups(quick=True)]
    assert any(n.startswith(expected_prefix) for n in names)


def test_backup_name_taken(plugin, app, allowed):
    plugin.on_api_command("backup", {"name": "twice"})

    response = plugin.on_api_command("backup", {"name": "twice"})

    assert body(response)["success"] is False
    assert "already in use" in body(response)["error"]


def test_backup_unexpected_error(plugin, app, allowed):
    with mock.patch.object(
        plugin._backup_handler, "create_backup", side_effect=RuntimeError("disk full")
    ):
        response = plugin.on_api_command("backup", {"name": "x"})

    assert body(response)["success"] is False
    plugin._logger.exception.assert_called_once()


def test_restore_round_trip(plugin, app, allowed):
    load_eeprom(plugin)
    plugin.on_api_command("backup", {"name": "good"})
    eeprom = plugin._eeprom_data.to_list()
    for entry in eeprom:
        if entry["name"] == "steps":
            entry["params"]["X"] = 1.0
    plugin._eeprom_data.from_list(eeprom)

    response = plugin.on_api_command("restore", {"name": "good"})

    assert body(response)["success"] is True
    assert body(response)["eeprom"]["steps"]["params"]["X"] == 80.0
    assert plugin._printer.sent[-2:] == ["M92 X80.0 Y80.0 Z800.0 E90.0", "M500"]


def test_restore_needs_a_ready_printer(plugin, app, allowed):
    plugin._printer.ready = False

    with pytest.raises(Conflict):
        plugin.on_api_command("restore", {"name": "good"})


def test_restore_missing_backup(plugin, app, allowed):
    response = plugin.on_api_command("restore", {"name": "missing"})

    assert body(response) == {
        "success": False,
        "error": "Backup specified does not exist",
    }


def test_delete_backup(plugin, app, allowed):
    plugin.on_api_command("backup", {"name": "old"})

    response = plugin.on_api_command("delete", {"name": "old"})

    assert body(response) == {"success": True, "backups": []}
    with pytest.raises(BackupMissingError):
        plugin._backup_handler.read_backup("old")


def test_delete_missing_backup(plugin, app, allowed):
    response = plugin.on_api_command("delete", {"name": "missing"})

    assert body(response)["success"] is False
    assert "could not be found" in body(response)["error"]


def test_delete_unexpected_error(plugin, app, allowed):
    with mock.patch.object(
        plugin._backup_handler, "delete_backup", side_effect=RuntimeError("io")
    ):
        response = plugin.on_api_command("delete", {"name": "x"})

    assert body(response)["success"] is False
    plugin._logger.exception.assert_called_once()


def test_upload_restore(plugin, app, allowed):
    load_eeprom(plugin)
    plugin.on_api_command("backup", {"name": "export"})
    exported = plugin._backup_handler.read_backup("export")
    plugin._printer.sent.clear()
    eeprom = plugin._eeprom_data.to_list()
    for entry in eeprom:
        if entry["name"] == "feedrate":
            entry["params"]["X"] = 1.0
    plugin._eeprom_data.from_list(eeprom)

    response = plugin.on_api_command("upload_restore", {"data": exported})

    assert body(response)["success"] is True
    assert plugin._printer.sent[-1] == "M500"


@pytest.mark.parametrize("data", [{"nonsense": 1}, [], ["version"], "text", 1, None])
def test_upload_restore_rejects_invalid_data(plugin, app, allowed, data):
    response = plugin.on_api_command("upload_restore", {"data": data})

    assert body(response) == {
        "success": False,
        "error": "Backup is not valid, could not restore it",
    }


def test_api_get_returns_everything(plugin, app, allowed):
    response = plugin.on_api_get(None)

    assert set(body(response)) == {"info", "stats", "eeprom", "backups"}


@pytest.mark.parametrize(
    "command", ["load", "save", "backup", "restore", "delete", "upload_restore", "reset"]
)
def test_commands_need_permission(plugin, app, allowed, command):
    for permission in (
        allowed.PLUGIN_EEPROM_MARLIN_READ,
        allowed.PLUGIN_EEPROM_MARLIN_EDIT,
        allowed.PLUGIN_EEPROM_MARLIN_RESET,
    ):
        permission.can.return_value = False

    with pytest.raises(Forbidden):
        plugin.on_api_command(command, {})


def test_api_get_needs_permission(plugin, app, allowed):
    allowed.PLUGIN_EEPROM_MARLIN_READ.can.return_value = False

    with pytest.raises(Forbidden):
        plugin.on_api_get(None)
