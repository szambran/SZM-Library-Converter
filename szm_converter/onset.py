"""
SZM Library Converter
Non-destructive onset detection v0.1.5.
"""

import math

import numpy as np
import soundfile as sf


VERSION = "0.1.5"


def analyze_onset(
    path,
    threshold_db=-30.0,
    preroll_ms=40.0,
    hold_ms=10.0
):
    if not math.isfinite(threshold_db) or threshold_db >= 0:
        raise ValueError("Threshold must be negative")

    if not math.isfinite(preroll_ms) or preroll_ms < 0:
        raise ValueError("Invalid preroll")

    if not math.isfinite(hold_ms) or hold_ms <= 0:
        raise ValueError("Invalid hold duration")

    result = {
        "onset_status": "undetermined",
        "sample_rate": None,
        "frames": None,
        "peak_dbfs": None,
        "onset_frame": None,
        "onset_ms": None,
        "suggested_start": 0,
        "suggested_start_ms": 0.0,
        "threshold_db": threshold_db,
        "preroll_ms": preroll_ms,
        "hold_ms": hold_ms,
        "error": None
    }

    try:
        audio, sr = sf.read(
            str(path),
            dtype="float32",
            always_2d=True
        )

        result["sample_rate"] = sr
        result["frames"] = len(audio)

        if len(audio) == 0:
            result["onset_status"] = "empty"
            return result

        if not np.all(np.isfinite(audio)):
            result["onset_status"] = "invalid_audio"
            return result

        # Preserve transients in every channel.
        envelope = np.max(np.abs(audio), axis=1)
        peak = float(np.max(envelope))

        if peak < 1e-6:
            result["onset_status"] = "silent"
            return result

        result["peak_dbfs"] = round(
            20 * np.log10(peak), 3
        )

        threshold = peak * 10 ** (
            threshold_db / 20
        )

        # Use short RMS windows to reduce false
        # detections caused by isolated spikes.
        window = max(1, round(sr * hold_ms / 1000))

        if len(envelope) < window:
            result["onset_status"] = "too_short"
            return result

        squared = envelope.astype(np.float64) ** 2

        cumulative = np.concatenate((
            [0.0], np.cumsum(squared)
        ))

        energy = (
            cumulative[window:]
            - cumulative[:-window]
        ) / window

        rms = np.sqrt(np.maximum(energy, 0))

        active = np.flatnonzero(rms >= threshold)

        if len(active) == 0:
            result["onset_status"] = "uncertain"
            return result

        onset = int(active[0])

        preroll = round(sr * preroll_ms / 1000)

        start = max(0, onset - preroll)

        result.update({
            "onset_status": "detected",
            "onset_frame": onset,
            "onset_ms": round(
                onset / sr * 1000, 3
            ),
            "suggested_start": start,
            "suggested_start_ms": round(
                start / sr * 1000, 3
            )
        })

    except Exception as exc:
        result["onset_status"] = "error"
        result["error"] = str(exc)

    return result
