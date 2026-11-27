"""
SZM Library Converter v0.3.4.
Temporal pitch stability assessment.
"""

import librosa
import numpy as np
import soundfile as sf

from scipy.signal import detrend, periodogram

from .fine_pitch import midi_frequency


VERSION = "0.3.4"


def classify_contour(cents, frame_rate):

    cents = np.asarray(cents, dtype=np.float64)

    if (
        cents.ndim != 1
        or not np.isfinite(frame_rate)
        or frame_rate <= 18
        or len(cents) < frame_rate
        or not np.all(np.isfinite(cents))
    ):
        raise ValueError("Invalid pitch contour")

    median = float(np.median(cents))

    spread = float(
        np.percentile(cents, 95)
        - np.percentile(cents, 5)
    )

    duration = (len(cents) - 1) / frame_rate

    times = np.arange(len(cents)) / frame_rate

    slope = float(
        np.polyfit(times, cents, 1)[0]
    )

    drift = slope * duration

    residual = detrend(cents)

    frequencies, power = periodogram(
        residual,
        fs=frame_rate,
        window="hann",
        scaling="spectrum"
    )

    band = (
        (frequencies >= 3)
        & (frequencies <= 9)
    )

    vibrato_rate = None
    periodicity = 0.0

    total_power = float(np.sum(power))

    if np.any(band) and total_power > 1e-12:

        indices = np.flatnonzero(band)

        index = indices[
            np.argmax(power[indices])
        ]

        vibrato_rate = float(frequencies[index])

        neighborhood = (
            np.abs(
                frequencies - vibrato_rate
            ) <= 1.0
        )

        periodicity = float(
            np.sum(power[neighborhood])
            / total_power
        )

    if spread <= 10:

        status = (
            "stable"
            if abs(median) <= 10
            else "stable_offset"
        )

    elif (
        spread >= 15
        and abs(drift) <= 15
        and periodicity >= 0.65
        and vibrato_rate is not None
    ):

        status = "vibrato_candidate"

    else:

        status = "variable_pitch"

    return {
        "temporal_status": status,
        "median_cents": round(median, 3),
        "pitch_spread_cents": round(spread, 3),
        "drift_cents": round(drift, 3),
        "vibrato_rate_hz": (
            round(vibrato_rate, 3)
            if status == "vibrato_candidate"
            else None
        ),
        "periodicity": round(periodicity, 4),
        "duration_seconds": round(duration, 3)
    }


def analyze_temporal_pitch(path, midi):

    result = {
        "temporal_status": "undetermined",
        "reference_midi": midi,
        "median_cents": None,
        "pitch_spread_cents": None,
        "drift_cents": None,
        "vibrato_rate_hz": None,
        "periodicity": None,
        "duration_seconds": None,
        "valid_ratio": None,
        "frames_analyzed": 0,
        "contour_cents": [],
        "error": None
    }

    try:

        if type(midi) is not int or not 0 <= midi <= 127:
            raise ValueError("Invalid MIDI note")

        reference = midi_frequency(midi)

        audio, sr = sf.read(
            str(path),
            dtype="float32",
            always_2d=True
        )

        if len(audio) < sr:
            result["temporal_status"] = "too_short"
            return result

        if not np.all(np.isfinite(audio)):
            raise ValueError("Invalid audio values")

        rms = np.sqrt(
            np.mean(
                audio.astype(np.float64) ** 2,
                axis=0
            )
        )

        signal = audio[:, int(np.argmax(rms))]

        peak = float(np.max(np.abs(signal)))

        if peak < 1e-6:
            result["temporal_status"] = "silent"
            return result

        active = np.flatnonzero(
            np.abs(signal) >= peak * 0.0316228
        )

        signal = signal[active[0]:active[-1] + 1]

        margin = int(len(signal) * 0.15)

        if len(signal) - 2 * margin >= sr * 2:
            signal = signal[margin:len(signal) - margin]

        maximum = sr * 3

        if len(signal) > maximum:

            offset = (len(signal) - maximum) // 2

            signal = signal[offset:offset + maximum]

        target_sr = 22050

        if sr != target_sr:

            signal = librosa.resample(
                signal,
                orig_sr=sr,
                target_sr=target_sr
            )

        frame_length = 2048
        hop_length = 128

        fmin = reference / 2 ** (2 / 12)
        fmax = reference * 2 ** (2 / 12)

        if (
            fmin < target_sr / (frame_length - 1)
            or fmax >= target_sr / 2
        ):
            result["temporal_status"] = "unsupported_range"
            return result

        if len(signal) < target_sr + frame_length:
            result["temporal_status"] = "too_short"
            return result

        frequencies = librosa.yin(
            signal,
            fmin=fmin,
            fmax=fmax,
            sr=target_sr,
            frame_length=frame_length,
            hop_length=hop_length,
            center=False
        )

        cents = 1200 * np.log2(
            frequencies / reference
        )

        frames = librosa.util.frame(
            signal,
            frame_length=frame_length,
            hop_length=hop_length
        )

        frame_rms = np.sqrt(
            np.mean(frames.astype(np.float64) ** 2, axis=0)
        )

        valid = (
            np.isfinite(cents)
            & (np.abs(cents) <= 100)
            & (frame_rms >= np.max(frame_rms) * 0.1)
        )

        ratio = float(np.mean(valid))

        result["valid_ratio"] = round(ratio, 4)
        result["frames_analyzed"] = len(cents)

        result["contour_cents"] = [
            round(float(value), 3) if ok else None
            for value, ok in zip(cents, valid)
        ]

        # Do not interpolate missing measurements:
        # preserve the original temporal spacing.
        if not np.all(valid):

            result["temporal_status"] = "review_required"
            return result

        frame_rate = target_sr / hop_length

        if len(cents) < frame_rate:
            result["temporal_status"] = "too_short"
            return result

        result.update(
            classify_contour(cents, frame_rate)
        )

    except Exception as exc:

        result["temporal_status"] = "error"
        result["error"] = str(exc)

    return result
