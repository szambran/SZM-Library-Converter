"""Persistent application preferences."""

from pathlib import Path

from PySide6.QtCore import QSettings, QByteArray


ORGANIZATION = "SZM"
APPLICATION = "SZM Library Converter"


DEFAULTS = {
    "preferences/remember_geometry": True,
    "preferences/remember_source": True,
    "preferences/remember_destination": True,
    "export/remember_package": True,
    "export/package": True,
}


class AppSettings:

    def __init__(self, storage=None):

        self.storage = (
            storage if storage is not None
            else QSettings(ORGANIZATION, APPLICATION)
        )

    def preference(self, key):

        if key not in DEFAULTS:
            raise KeyError(key)

        return self.storage.value(
            key, DEFAULTS[key], type=bool
        )

    def set_preference(self, key, value):

        if key not in DEFAULTS:
            raise KeyError(key)

        if not isinstance(value, bool):
            raise TypeError("Expected boolean preference")

        self.storage.setValue(key, value)

    def directory(self, kind):

        self._validate_directory_kind(kind)

        preference = (
            "preferences/remember_destination"
            if kind == "destination"
            else "preferences/remember_source"
        )

        if self.preference(preference):

            value = self.storage.value(
                f"paths/{kind}", "", type=str
            )

            if value and Path(value).is_dir():
                return Path(value)

        return Path.home()

    def remember_directory(self, kind, directory):

        self._validate_directory_kind(kind)

        preference = (
            "preferences/remember_destination"
            if kind == "destination"
            else "preferences/remember_source"
        )

        path = Path(directory).expanduser()

        if self.preference(preference) and path.is_dir():

            self.storage.setValue(
                f"paths/{kind}", str(path.resolve())
            )

    @staticmethod
    def _validate_directory_kind(kind):

        if kind not in ("source", "sfz", "destination"):
            raise ValueError("Invalid directory kind")

    def geometry(self):

        if not self.preference(
            "preferences/remember_geometry"
        ):
            return QByteArray()

        return self.storage.value(
            "window/geometry",
            QByteArray(),
            type=QByteArray
        )

    def remember_geometry(self, geometry):

        if self.preference("preferences/remember_geometry"):
            self.storage.setValue(
                "window/geometry", geometry
            )

    def package_enabled(self):

        if not self.preference("export/remember_package"):
            return DEFAULTS["export/package"]

        return self.preference("export/package")

    def remember_package(self, enabled):

        if self.preference("export/remember_package"):
            self.set_preference("export/package", enabled)

    def restore_defaults(self):

        for key in DEFAULTS:
            self.storage.remove(key)

        for group in ("paths", "window"):
            self.storage.remove(group)

        self.sync()

    def sync(self):

        self.storage.sync()
        return self.storage.status() == QSettings.Status.NoError
