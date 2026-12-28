"""BackupHandler on a real data folder: restarts, broken metadata, rescans and errors."""

# pylint: disable=protected-access,redefined-outer-name

import json
import os
from unittest import mock

import pytest

from octoprint_eeprom_marlin import backup

EEPROM = {"steps": {"command": "M92", "params": {"X": 80.0}}}


class FakePlugin:
    def __init__(self, folder):
        self.folder = str(folder)
        self._settings = mock.Mock()
        self._logger = mock.Mock()

    def get_plugin_data_folder(self):
        return self.folder


@pytest.fixture
def plugin(tmp_path):
    return FakePlugin(tmp_path)


def metadata_path(plugin):
    return os.path.join(plugin.folder, backup.METADATA_FILENAME)


def write_backup_file(plugin, filename, content):
    path = os.path.join(plugin.folder, backup.BACKUPS_PATH, filename)
    with open(path, "wb") as f:
        f.write(content)


def test_restart_reads_the_metadata_from_disk(plugin):
    first = backup.BackupHandler(plugin)
    first.create_backup("one", EEPROM, backup_time="2024-01-01 10:00:00")

    second = backup.BackupHandler(plugin)

    assert second.get_backups(quick=True) == [
        {"name": "one", "time": "2024-01-01 10:00:00"}
    ]
    assert second.metadata.get_backup_time("one") == "2024-01-01 10:00:00"
    assert second.metadata.get_backup_time("other") is None


@pytest.mark.parametrize(
    "content",
    [
        b'{"version": 1}',
        b'{"backups": []}',
        b'{"version": 1, "backups": "not a list"}',
        b'{"version": 1, "backu',
        b"",
        b"\xff\xfe",
        b"[]",
        b"null",
    ],
)
def test_invalid_metadata_is_rebuilt_from_the_folder(plugin, content):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("kept", EEPROM, backup_time="2024-02-02 12:00:00")
    write_backup_file(plugin, "broken.json", b"")
    with open(metadata_path(plugin), "wb") as f:
        f.write(content)

    rebuilt = backup.BackupHandler(plugin)

    expected = [{"name": "kept", "time": "2024-02-02 12:00:00"}]
    assert rebuilt.get_backups() == expected
    plugin._logger.warning.assert_any_call("Metadata was invalid, re-creating")
    with open(metadata_path(plugin), encoding="utf-8") as f:
        assert json.load(f) == {"version": 1, "backups": expected}


def test_missing_metadata_is_rebuilt_from_the_folder(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("a", EEPROM, backup_time="t1")
    handler.create_backup("b", EEPROM, backup_time="t2")
    os.remove(metadata_path(plugin))

    rebuilt = backup.BackupHandler(plugin)

    assert sorted(b["name"] for b in rebuilt.get_backups()) == ["a", "b"]


def test_metadata_without_read_permission_is_logged_and_raised(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("kept", EEPROM)

    with mock.patch("builtins.open", side_effect=PermissionError("not allowed")):
        with pytest.raises(PermissionError):
            backup.BackupHandler(plugin)

    plugin._logger.error.assert_called_with("Unknown error reading metadata")


def test_rebuilding_the_metadata_reads_each_backup_once(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("a", EEPROM, backup_time="t1")
    handler.create_backup("b", EEPROM, backup_time="t2")

    with mock.patch.object(handler, "read_backup", wraps=handler.read_backup) as read:
        backups = handler.get_backups(scan=True)

    assert sorted(call.args[0] for call in read.call_args_list) == ["a", "b"]
    assert sorted(backups, key=lambda b: b["name"]) == [
        {"name": "a", "time": "t1"},
        {"name": "b", "time": "t2"},
    ]


@pytest.mark.parametrize(
    "content",
    [b"", b"{not json", b"\xff\xfe", b"[]", b"null", b'{"name": "broken"}'],
)
def test_broken_backups_are_skipped_when_rebuilding(plugin, content):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("kept", EEPROM, backup_time="t1")
    write_backup_file(plugin, "broken.json", content)
    os.remove(metadata_path(plugin))

    rebuilt = backup.BackupHandler(plugin)

    assert rebuilt.get_backups() == [{"name": "kept", "time": "t1"}]
    (message,) = plugin._logger.warning.call_args.args
    assert "broken.json" in message
    path = os.path.join(plugin.folder, backup.BACKUPS_PATH, "broken.json")
    with open(path, "rb") as f:
        assert f.read() == content


@pytest.mark.parametrize(
    "filename", ["notes.txt", "kept.json.bak", "kept.txt", ".hidden"]
)
def test_other_files_are_ignored_when_rebuilding(plugin, filename):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("kept", EEPROM, backup_time="t1")
    write_backup_file(plugin, filename, b"no backup")
    os.remove(metadata_path(plugin))

    rebuilt = backup.BackupHandler(plugin)

    assert rebuilt.get_backups() == [{"name": "kept", "time": "t1"}]
    plugin._logger.warning.assert_not_called()


def test_unreadable_backup_is_skipped_when_rebuilding(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("a", EEPROM, backup_time="t1")
    handler.create_backup("b", EEPROM, backup_time="t2")
    handler.create_backup("c", EEPROM, backup_time="t3")
    read_backup = handler.read_backup

    def read(name):
        if name == "b":
            raise PermissionError("not allowed")
        return read_backup(name)

    with mock.patch.object(handler, "read_backup", side_effect=read):
        backups = handler.get_backups(scan=True)

    assert backups == [{"name": "a", "time": "t1"}, {"name": "c", "time": "t3"}]


def test_renamed_backups_are_listed_under_their_file_name(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("old", EEPROM, backup_time="t1")
    folder = os.path.join(plugin.folder, backup.BACKUPS_PATH)
    os.rename(os.path.join(folder, "old.json"), os.path.join(folder, "new.json"))
    os.remove(metadata_path(plugin))

    rebuilt = backup.BackupHandler(plugin)

    assert rebuilt.get_backups() == [{"name": "new", "time": "t1"}]
    assert rebuilt.read_backup("new")["data"] == EEPROM
    rebuilt.delete_backup("new")
    assert rebuilt.get_backups() == []


def test_backup_contents_are_validated(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("valid", EEPROM)

    assert handler._perform_validate(handler.read_backup("valid")) is True
    assert handler._perform_validate({"name": "x"}) is False


def test_delete_error_is_logged_and_raised(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("locked", EEPROM)

    with mock.patch("os.remove", side_effect=PermissionError("read-only")):
        with pytest.raises(PermissionError):
            handler.delete_backup("locked")

    assert handler.get_backups() == [
        {"name": "locked", "time": handler.metadata.get_backup_time("locked")}
    ]
    plugin._logger.exception.assert_called_once()


def test_delete_keeps_the_other_backups(plugin):
    handler = backup.BackupHandler(plugin)
    handler.create_backup("first", EEPROM, backup_time="t1")
    handler.create_backup("second", EEPROM, backup_time="t2")

    handler.delete_backup("first")

    assert handler.get_backups() == [{"name": "second", "time": "t2"}]


@pytest.mark.parametrize("name", ["../outside", "sub/dir", "bad\x00name"])
def test_names_outside_the_backup_folder_are_rejected(plugin, name):
    handler = backup.BackupHandler(plugin)

    with pytest.raises(backup.BackupMissingError):
        handler.read_backup(name)


def test_creating_an_existing_backup_folder_is_logged(plugin):
    handler = backup.BackupHandler(plugin)

    handler.create_backup_path()

    plugin._logger.error.assert_called_once_with(
        "Tried to create backup path but it already existed"
    )


def test_metadata_backup_path_lookup(plugin, tmp_path):
    (tmp_path / "present.json").write_text("{}")
    metadata = backup.MetaData(
        str(tmp_path / "meta.json"), {"version": 1, "backups": []}, str(tmp_path)
    )

    assert metadata.get_backup_path("present.json") == str(tmp_path / "present.json")
    with pytest.raises(backup.BackupMissingError):
        metadata.get_backup_path("absent.json")
