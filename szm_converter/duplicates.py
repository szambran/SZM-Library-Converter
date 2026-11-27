"""
SZM Library Converter
Duplicate detection engine v0.1.6.
"""

import hashlib
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf


VERSION = "0.1.6"
BLOCK_SIZE = 65536


def file_sha256(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as file:
        while block := file.read(1024 * 1024):
            digest.update(block)

    return digest.hexdigest()


def audio_sha256(path):
    digest = hashlib.sha256()

    with sf.SoundFile(str(path), mode="r") as audio:

        digest.update(b"SZM_AUDIO_F64LE_V1")

        digest.update(struct.pack(
            "<IIQ",
            audio.samplerate,
            audio.channels,
            audio.frames
        ))

        for block in audio.blocks(
            blocksize=BLOCK_SIZE,
            dtype="float64",
            always_2d=True
        ):
            if not np.all(np.isfinite(block)):
                raise ValueError("Invalid audio values")

            canonical = np.asarray(
                block,
                dtype="<f8",
                order="C"
            )

            canonical[canonical == 0] = 0.0

            digest.update(canonical.tobytes())

    return digest.hexdigest()


def fingerprint(path):
    result = {
        "file_sha256": None,
        "audio_sha256": None,
        "hash_status": "ok",
        "error": None
    }

    try:
        result["file_sha256"] = file_sha256(path)
        result["audio_sha256"] = audio_sha256(path)

    except Exception as exc:
        result["hash_status"] = "error"
        result["error"] = str(exc)

    return result


def duplicate_groups(samples, key):
    groups = defaultdict(list)

    for sample in samples:
        digest = sample.get(key)

        if digest:
            groups[digest].append(sample["file"])

    return [
        {
            "sha256": digest,
            "count": len(files),
            "files": sorted(files)
        }
        for digest, files in sorted(groups.items())
        if len(files) > 1
    ]
