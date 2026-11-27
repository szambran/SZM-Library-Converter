"""Shared filesystem safety checks."""

from pathlib import Path


def validate_new_destination(destination):
    """Reject existing destinations before resolving paths."""

    path = Path(destination).expanduser()

    if path.is_symlink() or path.exists():
        raise FileExistsError(path)

    resolved = path.resolve()

    if resolved.is_symlink() or resolved.exists():
        raise FileExistsError(resolved)

    return resolved


import os
import stat
import shutil
import warnings
from contextlib import contextmanager


def output_identity(path):
    info = Path(path).lstat()
    return (info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode))


def stream_identity(stream):
    info = os.fstat(stream.fileno())
    return (info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode))


def cleanup_owned(path, identity):
    """Best-effort cleanup; never knowingly delete a replacement."""
    if identity is None:
        return False
    path = Path(path)
    try:
        if output_identity(path) != identity:
            warnings.warn(f"Output replaced; retained: {path}", RuntimeWarning)
            return False
        if identity[2] == stat.S_IFDIR:
            shutil.rmtree(path)
        elif identity[2] == stat.S_IFREG:
            path.unlink()
        else:
            return False
        return True
    except FileNotFoundError:
        return False
    except OSError as exc:
        warnings.warn(f"Cleanup failed: {path}: {exc}", RuntimeWarning)
        return False


@contextmanager
def exclusive_output(path):
    identity = None
    try:
        with Path(path).open("xb") as stream:
            identity = stream_identity(stream)
            yield stream
    except BaseException:
        cleanup_owned(path, identity)
        raise
