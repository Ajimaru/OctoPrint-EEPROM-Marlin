"""
Handles backing up, saving, loading, restoring and more related to the backups
"""

__license__ = "GNU Affero General Public License http://www.gnu.org/licenses/agpl.html"
__copyright__ = (
    "Copyright (C) 2020 Charlie Powell - Released under terms of the AGPLv3 License"
)
import json
import os
import time

from octoprint.util import to_unicode

METADATA_FILENAME = "backup_metadata.json"
METDATA_VERSION = 1  # Incremented when the schema has to be changed
BACKUPS_PATH = "backups"  # eg. ~/.octoprint/plugins/eeprom_marlin/backups
BACKUP_VERSION = 1  # Incremented when the schema has to be changed

# speaking of schemas, here's what they are looking like
# METADATA = \
#     {
#         "version": METDATA_VERSION,
#         "backups": [
#             {
#                 "name": backup_filename,
#                 "time": backup_time,
#             }
#         ]
#     }
# BACKUP = \
#     {
#         "version": BACKUP_VERSION,
#         "time": backup_time,
#         "name": backup_filename,
#         "data" response from eeprom data class (json)
#     }


class BackupHandler:
    """
    Class encapsulating backup handling
    Holds metadata on the names of backups,
    creating backups, reading backups, validating and more

    """

    def __init__(self, plugin):
        self.plugin = plugin
        self._data_folder = self.plugin.get_plugin_data_folder()
        self._settings = plugin._settings
        self._logger = plugin._logger
        self._metadata_file_path = os.path.join(self._data_folder, METADATA_FILENAME)
        self.metadata = None

        if not self.test_backup_path():
            self.create_backup_path()

        # Make sure we have the metadata available
        try:
            # Try read from disk
            self.get_backups(quick=False)
            self._logger.info("Backup metadata initialised")
        except MetadataMissingError:
            # Expected on the first start and after the backup folder was cleared.
            self._logger.info("No backup metadata yet, creating it")
            self.get_backups(scan=True)
        except MetadataInvalidError as e:
            self._logger.exception(e)
            self._logger.warning("Metadata was invalid, re-creating")
            self.get_backups(scan=True)
        except Exception as e:
            self._logger.error("Unknown error reading metadata")
            self._logger.exception(e)
            raise

    def get_backups(self, quick=True, scan=False):
        """
        Find all backups registered in the system if reload is true, scans folder &
        regenerates metadata - this could be a performance hit otherwise checks metadata
        file on disk, doesn't scan folder :return: list: list of backup names
        """
        if quick and not scan and isinstance(self.metadata, MetaData):
            # Return what we already have in memory
            return self.metadata.backups

        if not scan:
            # Read metadata from disk, don't scan
            if not os.path.exists(self._metadata_file_path):
                raise MetadataMissingError(
                    "Could not locate metadata file at {}".format(
                        self._metadata_file_path
                    )
                )

            with open(self._metadata_file_path) as metadata:
                try:
                    data = json.load(metadata)
                except ValueError as e:
                    # Half written, empty or no valid text. Only an index is lost, the
                    # backups themselves hold everything needed to rebuild it.
                    raise MetadataInvalidError(
                        f"Unreadable metadata file at {self._metadata_file_path}"
                    ) from e
                if not self._validate_metadata(data):
                    raise MetadataInvalidError(
                        f"Invalid metadata file at {self._metadata_file_path}"
                    )
                else:
                    self.metadata = MetaData(
                        self._metadata_file_path, data, self._data_folder
                    )
            return self.metadata.backups

        else:
            # This reads *every* backup to find its time, so it only runs when the
            # metadata file is missing or invalid
            backups = self._scan_backup_folder()
            self.metadata = MetaData(
                self._metadata_file_path,
                {"version": METDATA_VERSION, "backups": backups},
                self._data_folder,
            )
            return self.metadata.backups

    def create_backup(self, name, data, backup_time=None):
        """
        Creates a backup on the filesystem of data, with a name & time
        :param name: what to call the backup
        :param data: json data from the EEPROM
        :param backup_time: override the default time of 'now'
        :return: None
        """
        for backup in self.metadata.backups:
            if backup["name"] == name:
                raise BackupNameTakenError(f"Backup {name} already exists!")

        if not backup_time:
            now = time.strftime("%Y-%m-%d %H:%M:%S")
        else:
            now = backup_time

        with open(self._get_backup_filename(name), "w") as backup_file:
            backup_file.write(
                to_unicode(
                    json.dumps(
                        {
                            "name": name,
                            "time": now,
                            "version": BACKUP_VERSION,
                            "data": data,
                        }
                    )
                )
            )

        self.metadata.add_backup(name, now)

    def read_backup(self, name):
        """
        Read & return backup data
        Validation MUST be done downstream by the parser
        :param name: backup name
        :return: data: JSON data from the backup
        :raises BackupMissingError if backup couldn't be found.
        """
        if not os.path.exists(self._get_backup_filename(name)):
            raise BackupMissingError(f"Backup could not be loaded from {name}")

        with open(self._get_backup_filename(name)) as backup_file:
            data = json.load(backup_file)

        return data

    def delete_backup(self, name):
        """Delete a backup file and its metadata entry.

        Args:
            name: Backup name.

        Raises:
            BackupMissingError: The backup file does not exist.
        """
        backup_path = self._get_backup_filename(name)
        if not os.path.exists(backup_path):
            raise BackupMissingError(
                f"Could not delete backup at {backup_path}, it is not there"
            )
        try:
            os.remove(backup_path)
        except Exception as e:
            self._logger.error(f"There was an error deleting {backup_path}")
            self._logger.exception(e)
            raise

        self.metadata.remove_backup(name)

    def _get_backup_filename(self, name):
        """
        Joins backup name to the intended storage location
        :param name:
        :return:
        :raises BackupMissingError if the name points outside the backup folder.
        """
        folder = os.path.realpath(os.path.join(self._data_folder, BACKUPS_PATH))
        try:
            path = os.path.realpath(os.path.join(folder, f"{name}.json"))
        except ValueError:
            path = None
        if path is None or os.path.dirname(path) != folder:
            raise BackupMissingError(f"Invalid backup name {name!r}")
        return path

    def _validate_metadata(self, data):
        """
        Quick test that the metadata file looks like a metadata file
        :param data: contents of the file
        :return: bool: Whether the data looks valid (true) or not (false)
        """
        try:
            data["version"]
            backups = data["backups"]
            if isinstance(backups, list):
                return True
            else:
                return False
        except (KeyError, TypeError):
            # TypeError: valid JSON, but not an object
            return False

    @staticmethod
    def _perform_validate(data):
        """
        Basic check that the required items such as name, date & version exist
        :param data: contents of a backup
        :return: bool: if the backup is valid
        """
        try:
            data["version"]
            data["time"]
            data["name"]
            data["data"]
            return True
        except (KeyError, TypeError):
            # TypeError: valid JSON, but not an object
            return False

    def _scan_backup_folder(self):
        """
        Reads every backup in the folder once and collects its metadata. Files that are
        not a valid backup are left alone and skipped.
        :return: list: name & time of each valid backup
        """
        backups = []
        # Only the folder itself, not its subfolders
        _path, _dirnames, filenames = next(
            os.walk(os.path.join(self._data_folder, BACKUPS_PATH))
        )
        for file in sorted(filenames):
            name, ext = os.path.splitext(file)
            if ext != ".json":
                continue

            try:
                data = self.read_backup(name)
            except (BackupMissingError, OSError, ValueError) as e:
                # ValueError: no valid JSON or no valid text
                self._logger.warning(f"Skipping unreadable backup {file}: {e}")
                continue

            if not self._perform_validate(data):
                self._logger.warning(f"Skipping {file}, it is not a valid backup")
                continue

            # Backups are read by file name, which differs from data["name"] once the file
            # was renamed
            backups.append({"name": name, "time": data["time"]})

        return backups

    def test_backup_path(self):
        """
        Tests if the path exists
        :param path: path relative to data folder to test
        :return: bool: if path is valid
        """
        return os.path.exists(os.path.join(self._data_folder, BACKUPS_PATH))

    def create_backup_path(self):
        """
        Creates a directory under path, relative to plugin data folder
        :param path: path relative to data folder to create
        :return: None
        """
        try:
            os.mkdir(os.path.join(self._data_folder, BACKUPS_PATH))
        except FileExistsError:
            self._logger.error("Tried to create backup path but it already existed")


class MetaData:
    """Index of the stored backups, saved as metadata file in the plugin folder."""

    def __init__(self, path, metadata, plugin_folder):
        self.path = path
        self.folder = plugin_folder
        self.version = metadata["version"]
        self.backups = metadata["backups"]
        self.save_metadata()

    def get_backup_time(self, name):
        """
        Grabs the time for a specified backup
        :param name: backup filename
        :return: str: timestamp of backup
        """
        for backup in self.backups:
            if backup["name"] == name:
                return backup["time"]

    def get_backup_path(self, name):
        """
        Simple validation on a path in the metadata file
        raises BackupMissingError if it can't be found
        :param name: (str) name of backup
        :return: path
        """
        path = os.path.join(self.folder, name)
        if not os.path.exists(path):
            raise BackupMissingError(f"Backup not found at {path}")
        else:
            return path

    def save_metadata(self):
        """
        Write metadata to disk
        :return: None
        """
        data = {"version": self.version, "backups": self.backups}
        with open(self.path, "w", encoding="utf-8") as metadata_file:
            metadata_file.write(to_unicode(json.dumps(data)))

    def add_backup(self, name, time):
        """
        Append a backup to the metadata list & save it
        :param name: backup name
        :param time: backup time
        :return: None
        """
        data = {"name": name, "time": time}
        self.backups.append(data)
        self.save_metadata()

    def remove_backup(self, name):
        """
        Remove a backup from the metadata & save it
        :param name: name of backup to remove
        :return: none
        """
        backups = []
        for backup in self.backups:
            if backup["name"] != name:
                backups.append(backup)

        self.backups = backups
        self.save_metadata()


class MetadataMissingError(Exception):
    """Metadata file has gone missing"""

    pass


class MetadataInvalidError(Exception):
    """Metadata file seems invalid"""

    pass


class BackupMissingError(Exception):
    """Backup file has gone missing"""

    pass


class BackupInvalidError(Exception):
    """Backup file seems invalid"""

    pass


class BackupNameTakenError(Exception):
    """The backup name already exists!"""

    pass
