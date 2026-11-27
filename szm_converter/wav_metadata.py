"""
SZM Library Converter
RIFF/WAVE metadata reader v0.1.4.

Read-only inspection of standard little-endian WAV files.
"""

import struct
from pathlib import Path


VERSION = "0.1.4"


def parse_smpl(data):
    if len(data) < 36:
        raise ValueError("Invalid smpl header")

    fields = struct.unpack_from("<9I", data)

    loop_count = fields[7]

    if loop_count > (len(data) - 36) // 24:
        raise ValueError("Truncated smpl loop table")

    loops = []

    for i in range(loop_count):
        values = struct.unpack_from(
            "<6I", data, 36 + i * 24
        )

        loops.append({
            "cue_id": values[0],
            "type": values[1],
            "start": values[2],
            "end_inclusive": values[3],
            "fraction": values[4],
            "play_count": values[5]
        })

    return {
        "manufacturer": fields[0],
        "product": fields[1],
        "sample_period_ns": fields[2],
        "midi_unity_note": fields[3],
        "pitch_fraction": fields[4],
        "pitch_fraction_cents": round(
            fields[4] / 2**32 * 100, 6
        ),
        "loop_count": loop_count,
        "loops": loops
    }


def parse_inst(data):
    if len(data) < 7:
        raise ValueError("Invalid inst chunk")

    values = struct.unpack_from("<BbbBBBB", data)

    return {
        "root_note": values[0],
        "fine_tune_cents": values[1],
        "gain_db": values[2],
        "lo_note": values[3],
        "hi_note": values[4],
        "lo_velocity": values[5],
        "hi_velocity": values[6]
    }


def parse_cue(data):
    if len(data) < 4:
        raise ValueError("Invalid cue header")

    count = struct.unpack_from("<I", data)[0]

    if count > (len(data) - 4) // 24:
        raise ValueError("Truncated cue table")

    markers = []

    for i in range(count):
        values = struct.unpack_from(
            "<II4sIII", data, 4 + i * 24
        )

        markers.append({
            "id": values[0],
            "position": values[1],
            "chunk_id": values[2].decode(
                "ascii", errors="replace"
            ),
            "chunk_start": values[3],
            "block_start": values[4],
            "sample_offset": values[5]
        })

    return markers


def read_wav_metadata(path):
    path = Path(path)

    result = {
        "status": "ok",
        "chunks": [],
        "smpl": None,
        "inst": None,
        "cue": [],
        "warnings": []
    }

    parsers = {
        b"smpl": parse_smpl,
        b"inst": parse_inst,
        b"cue ": parse_cue
    }

    try:
        with path.open("rb") as file:
            header = file.read(12)

            if (
                len(header) != 12
                or header[:4] != b"RIFF"
                or header[8:12] != b"WAVE"
            ):
                result["status"] = "unsupported"
                return result

            riff_size = struct.unpack_from(
                "<I", header, 4
            )[0]

            file_size = path.stat().st_size
            riff_end = riff_size + 8

            if riff_end < 12 or riff_end > file_size:
                raise ValueError("Invalid RIFF size")

            seen = set()

            while file.tell() + 8 <= riff_end:
                chunk_header = file.read(8)

                chunk_id, size = struct.unpack(
                    "<4sI", chunk_header
                )

                offset = file.tell()
                next_offset = offset + size + (size % 2)

                if next_offset > riff_end:
                    raise ValueError(
                        "Chunk exceeds RIFF boundary"
                    )

                name = chunk_id.decode(
                    "ascii", errors="replace"
                )

                result["chunks"].append({
                    "id": name,
                    "size": size
                })

                if chunk_id in parsers:
                    key = name.strip()

                    if chunk_id in seen:
                        result["warnings"].append(
                            f"Duplicate {key} chunk"
                        )

                    elif size > 16 * 1024 * 1024:
                        result["warnings"].append(
                            f"{key} chunk too large"
                        )

                    else:
                        try:
                            data = file.read(size)
                            result[key] = parsers[
                                chunk_id
                            ](data)

                        except ValueError as exc:
                            result["warnings"].append(
                                f"{key}: {exc}"
                            )

                    seen.add(chunk_id)

                file.seek(next_offset)

            if file.tell() != riff_end:
                result["warnings"].append(
                    "Incomplete trailing chunk header"
                )

    except (OSError, ValueError, struct.error) as exc:
        result["status"] = "error"
        result["warnings"].append(str(exc))

    if result["warnings"] and result["status"] == "ok":
        result["status"] = "review_required"

    return result
