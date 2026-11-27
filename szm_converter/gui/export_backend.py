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


def export_acoustic(source, mapping, parent,
                    create_package=True):

    import re

    from szm_converter.converter import (
        convert_library,
        validate_mapping,
        safe_source
    )
    from szm_converter.onset import analyze_onset

    source = Path(source).resolve()
    parent = Path(parent).resolve()

    if not source.is_dir():
        raise ValueError("Source directory not found")

    if not parent.is_dir():
        raise ValueError("Destination folder not found")

    if parent == source or parent.is_relative_to(source):
        raise ValueError("Destination must be outside source")

    name = re.sub(
        r"[^A-Za-z0-9 _-]", "_", source.name
    ).strip()[:80] or "Converted Instrument"

    destination = parent / f"{name} Converted"
    package = parent / f"{name}.dslibrary"

    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))

    if create_package and (
        package.exists() or package.is_symlink()
    ):
        raise FileExistsError(str(package))

    zones = validate_mapping(mapping)

    onsets = []
    filenames = sorted({
        zone["file"] for zone in zones
    })

    for filename in filenames:

        original = safe_source(source, filename)
        result = analyze_onset(original)

        onsets.append({
            **result,
            "file": filename
        })

    conversion = convert_library(
        source,
        mapping,
        onsets,
        destination,
        name=name
    )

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
