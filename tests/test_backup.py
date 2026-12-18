import json
import os
import tempfile
import time
import unittest
from unittest import mock

from octoprint_eeprom_marlin import backup

OPEN_SIGNATURE = "builtins.open"
MOCK_PLUGIN_DATAFOLDER = "/home/pi/.octoprint/data/eeprom_marlin"


class BackupTestCase(unittest.TestCase):
    def test_metadata_cls(self):
        time1 = time.asctime(time.localtime())
        time2 = time.asctime(time.localtime())

        mock_meta = {
            "version": backup.METDATA_VERSION,
            "backups": [
                {"name": "backup1", "time": time1},
                {"name": "backup2", "time": time2},
            ],
        }
        with mock.patch(OPEN_SIGNATURE, mock.mock_open()):
            metadata = backup.MetaData(
                MOCK_PLUGIN_DATAFOLDER + "/" + backup.METADATA_FILENAME,
                mock_meta,
                MOCK_PLUGIN_DATAFOLDER,
            )

        self.assertEqual(metadata.backups, mock_meta["backups"])
        self.assertEqual(metadata.version, mock_meta["version"])


class BackupFileTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        data_folder = os.path.join(self._tmp.name, "data")
        os.mkdir(data_folder)

        plugin = mock.MagicMock()
        plugin.get_plugin_data_folder.return_value = data_folder
        self.handler = backup.BackupHandler(plugin)

        # A JSON file outside the backup folder, reachable as "../../outside".
        self.outside = os.path.join(self._tmp.name, "outside.json")
        with open(self.outside, "w") as outside_file:
            json.dump({"name": "x", "time": "t", "version": 1, "data": {}}, outside_file)

    def test_round_trip(self):
        self.handler.create_backup("good-backup", {"steps": 1})

        self.assertEqual(self.handler.read_backup("good-backup")["data"], {"steps": 1})
        self.handler.delete_backup("good-backup")
        with self.assertRaises(backup.BackupMissingError):
            self.handler.read_backup("good-backup")

    def test_names_outside_backup_folder_are_rejected(self):
        names = [
            "../../outside",
            "../outside",
            os.path.join(self._tmp.name, "outside"),
            "sub/backup",
            "null\0byte",
        ]
        for name in names:
            with self.subTest(name=name):
                with self.assertRaises(backup.BackupMissingError):
                    self.handler.read_backup(name)
                with self.assertRaises(backup.BackupMissingError):
                    self.handler.delete_backup(name)

        self.assertTrue(os.path.exists(self.outside))
