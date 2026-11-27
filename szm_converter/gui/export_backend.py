"""GUI integration for library export."""

from pathlib import Path

from szm_converter.sfz_export import export_sfz
from szm_converter.packager import package_library


def export_library(source, parent, create_package=True):

    source = Path(source).resolve()
    parent = Path(parent).resolve()

    if not source.is_file():
        raise ValueError("Source SFZ not found")

    if not parent.is_dir():
        raise ValueError("Destination folder not found")

    name = source.stem

    destination = parent / f"{name} Converted"
    package = parent / f"{name}.dslibrary"

    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))

    if create_package and (
        package.exists() or package.is_symlink()
    ):
        raise FileExistsError(str(package))

    conversion = export_sfz(source, destination)

    packaging = None

    if create_package:
        packaging = package_library(
            destination, package
        )

    return {
        "instrument": name,
        "destination": str(destination),
        "package": str(package) if create_package else None,
        "conversion": conversion,
        "packaging": packaging
    }
