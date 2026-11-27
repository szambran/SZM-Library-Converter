"""SZM file integrity verification."""

import hashlib
from pathlib import Path


VERSION = "0.3.6"


def safe_file(root, filename):

    root = Path(root).resolve()
    relative = Path(filename)

    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Unsafe path")

    path = (root / relative).resolve()

    if not path.is_relative_to(root):
        raise ValueError("Path outside library")

    if not path.is_file():
        raise FileNotFoundError(path)

    return path


def sha256_file(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as stream:

        for block in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):
            digest.update(block)

    return digest.hexdigest()


def build_manifest(root, filenames):

    files = {}

    for filename in sorted(filenames):

        if filename in files:
            raise ValueError("Duplicate filename")

        path = safe_file(root, filename)

        files[filename] = {
            "sha256": sha256_file(path),
            "size_bytes": path.stat().st_size
        }

    return {
        "integrity_version": VERSION,
        "algorithm": "SHA-256",
        "files": files
    }


def verify_manifest(root, manifest):

    if manifest.get("algorithm") != "SHA-256":
        raise ValueError("Unsupported algorithm")

    errors = []

    for filename, expected in manifest["files"].items():

        try:

            path = safe_file(root, filename)

            if (
                path.stat().st_size
                != expected["size_bytes"]
                or sha256_file(path)
                != expected["sha256"]
            ):
                errors.append({
                    "file": filename,
                    "reason": "File modified"
                })

        except (OSError, ValueError) as exc:

            errors.append({
                "file": filename,
                "reason": str(exc)
            })

    return {
        "valid": not errors,
        "checked": len(manifest["files"]),
        "errors": errors
    }
