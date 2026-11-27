"""
SZM Library Converter v0.3.3.
Fine spectral pitch estimation.
"""

import numpy as np
import soundfile as sf


VERSION = "0.3.3"


def midi_frequency(midi):

    return 440.0 * 2.0 ** ((midi - 69) / 12)


def cents_difference(frequency, reference):

    return 1200.0 * np.log2(
        frequency / reference
    )


def interpolate_peak(spectrum, index):

    if index <= 0 or index >= len(spectrum) - 1:
        return float(index)

    left, center, right = np.log(
        np.maximum(
            spectrum[index - 1:index + 2],
            1e-20
        )
    )

    denominator = left - 2 * center + right

    if abs(denominator) < 1e-15:
        return float(index)

    offset = 0.5 * (left - right) / denominator

    return index + float(
        np.clip(offset, -0.5, 0.5)
    )


def analyze_fine_pitch(path, midi):

    result = {
        "fine_pitch_status": "undetermined",
        "reference_midi": midi,
        "reference_hz": None,
        "fine_frequency_hz": None,
        "fine_tuning_cents": None,
        "harmonics_used": 0,
        "harmonic_spread_cents": None,
        "error": None
    }

    try:

        if type(midi) is not int or not 0 <= midi <= 127:
            raise ValueError("Invalid MIDI note")

        reference = midi_frequency(midi)

        result["reference_hz"] = round(
            reference, 6
        )

        audio, sr = sf.read(
            str(path),
            dtype="float32",
            always_2d=True
        )

        if len(audio) < sr:
            result["fine_pitch_status"] = "too_short"
            return result

        if not np.all(np.isfinite(audio)):
            raise ValueError("Invalid audio values")

        rms = np.sqrt(
            np.mean(audio.astype(np.float64) ** 2, axis=0)
        )

        channel = int(np.argmax(rms))

        signal = audio[:, channel].astype(np.float64)

        peak = np.max(np.abs(signal))

        if peak < 1e-6:
            result["fine_pitch_status"] = "silent"
            return result

        active = np.flatnonzero(
            np.abs(signal) >= peak * 0.0316228
        )

        signal = signal[active[0]:active[-1] + 1]

        if len(signal) < sr:
            result["fine_pitch_status"] = "too_short"
            return result

        # Avoid attacks and release tails.
        margin = int(len(signal) * 0.15)

        if len(signal) - 2 * margin >= sr:
            signal = signal[margin:len(signal) - margin]

        # Analyze a central region of up to 3 seconds.
        maximum = sr * 3

        if len(signal) > maximum:

            offset = (len(signal) - maximum) // 2

            signal = signal[offset:offset + maximum]

        signal -= np.mean(signal)

        window = np.hanning(len(signal))

        nfft = 1 << (len(signal) * 4 - 1).bit_length()

        spectrum = np.abs(
            np.fft.rfft(signal * window, n=nfft)
        )

        bin_hz = sr / nfft

        spectral_peak = float(np.max(spectrum))

        if spectral_peak < 1e-10:
            result["fine_pitch_status"] = "silent"
            return result

        estimates = []

        for harmonic in range(1, 7):

            expected = reference * harmonic

            lower = expected * 2 ** (-70 / 1200)
            upper = expected * 2 ** (70 / 1200)

            if upper >= sr / 2:
                break

            lo = max(1, int(np.ceil(lower / bin_hz)))
            hi = min(
                len(spectrum) - 2,
                int(np.floor(upper / bin_hz))
            )

            if hi <= lo:
                continue

            index = lo + int(
                np.argmax(spectrum[lo:hi + 1])
            )

            magnitude = float(spectrum[index])

            if magnitude < spectral_peak * 0.01:
                continue

            if (
                magnitude < spectrum[index - 1]
                or magnitude < spectrum[index + 1]
            ):
                continue

            refined = interpolate_peak(
                spectrum, index
            )

            frequency = refined * bin_hz / harmonic

            cents = float(
                cents_difference(frequency, reference)
            )

            estimates.append((
                frequency,
                cents,
                magnitude
            ))

        if not estimates:
            result["fine_pitch_status"] = "no_candidate"
            return result

        deviations = np.array([
            item[1] for item in estimates
        ])

        weights = np.array([
            item[2] for item in estimates
        ])

        spread = float(np.ptp(deviations))

        cents = float(
            np.average(deviations, weights=weights)
        )

        frequency = reference * 2 ** (cents / 1200)

        result.update({
            "fine_pitch_status": (
                "candidate" if spread <= 5
                else "review_required"
            ),
            "fine_frequency_hz": round(frequency, 6),
            "fine_tuning_cents": round(cents, 3),
            "harmonics_used": len(estimates),
            "harmonic_spread_cents": round(spread, 3)
        })

    except Exception as exc:

        result["fine_pitch_status"] = "error"
        result["error"] = str(exc)

    return result
