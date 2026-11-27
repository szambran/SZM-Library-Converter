"""
SZM Library Converter
Acoustic pitch analysis using pYIN.
"""

import numpy as np
import librosa
import soundfile as sf


def analyze_pitch(path):
    result = {
        "pitch_status": "undetermined",
        "frequency_hz": None,
        "acoustic_midi": None,
        "acoustic_note": None,
        "tuning_cents": None,
        "voiced_ratio": None,
        "voiced_probability": None,
        "pitch_spread_cents": None,
        "pitch_error": None
    }

    try:
        audio, sr = sf.read(
            str(path),
            dtype="float32",
            always_2d=True
        )

        if len(audio) == 0:
            result["pitch_status"] = "empty"
            return result

        # Select the channel with highest RMS.
        rms = np.sqrt(np.mean(audio ** 2, axis=0))
        y = audio[:, int(np.argmax(rms))]

        peak = float(np.max(np.abs(y)))

        if not np.isfinite(peak) or peak < 1e-6:
            result["pitch_status"] = "silent_or_invalid"
            return result

        # Locate audible content without editing the file.
        active = np.flatnonzero(
            np.abs(y) >= peak * 0.0316228
        )

        if len(active) == 0:
            return result

        start = int(active[0])
        end = int(active[-1]) + 1

        # Prefer the central part of the audible signal.
        length = end - start
        margin = int(length * 0.15)

        if length - 2 * margin >= sr:
            start += margin
            end -= margin

        y = y[start:end]

        # Limit analysis to three seconds.
        max_frames = sr * 3

        if len(y) > max_frames:
            offset = (len(y) - max_frames) // 2
            y = y[offset:offset + max_frames]

        target_sr = 22050

        if sr != target_sr:
            y = librosa.resample(
                y,
                orig_sr=sr,
                target_sr=target_sr
            )
            sr = target_sr

        frame_length = 4096
        hop_length = 512

        if len(y) < frame_length:
            result["pitch_status"] = "too_short"
            return result

        y = y / max(float(np.max(np.abs(y))), 1e-9)

        f0, voiced, probabilities = librosa.pyin(
            y,
            fmin=27.5,
            fmax=2093.0,
            sr=sr,
            frame_length=frame_length,
            hop_length=hop_length,
            center=False
        )

        valid = (
            np.isfinite(f0)
            & np.asarray(voiced, dtype=bool)
        )

        voiced_ratio = float(np.mean(valid))
        result["voiced_ratio"] = round(voiced_ratio, 4)

        if not np.any(valid):
            result["pitch_status"] = "unpitched"
            return result

        frequencies = f0[valid]
        midi_values = librosa.hz_to_midi(frequencies)

        midi_float = float(np.median(midi_values))
        midi = int(round(midi_float))

        frequency = float(librosa.midi_to_hz(midi_float))
        cents = (midi_float - midi) * 100

        spread = float(
            np.percentile(midi_values, 90)
            - np.percentile(midi_values, 10)
        ) * 100

        probability = float(
            np.nanmedian(probabilities[valid])
        )

        result.update({
            "frequency_hz": round(frequency, 4),
            "acoustic_midi": midi,
            "acoustic_note": str(
                librosa.midi_to_note(midi, unicode=False)
            ),
            "tuning_cents": round(cents, 2),
            "voiced_probability": round(probability, 4),
            "pitch_spread_cents": round(spread, 2)
        })

        if (
            voiced_ratio >= 0.60
            and probability >= 0.50
            and spread <= 100
        ):
            result["pitch_status"] = "stable_candidate"
        else:
            result["pitch_status"] = "uncertain"

    except Exception as exc:
        result["pitch_status"] = "error"
        result["pitch_error"] = str(exc)

    return result
