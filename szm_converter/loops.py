"""
SZM Library Converter v0.3.0.
Non-destructive sustain loop analysis.
"""

import numpy as np
import soundfile as sf


VERSION = "0.3.0"


def _refine_end(audio, begin, end, lower, upper, crossfade, window,
                minimum_rms, min_correlation):
    """Search integer-frame offsets with the original quality criteria."""
    from scipy.signal import correlate

    a = audio[begin-crossfade-window:begin-crossfade].astype(np.float64)
    b = audio[lower-crossfade-window:upper-crossfade].astype(np.float64)
    centered = a - a.mean(axis=0)
    norm = np.linalg.norm(centered)
    if norm < 1e-10:
        return None
    dots = sum(correlate(b[:, c], centered[:, c], mode="valid", method="fft")
               for c in range(a.shape[1]))
    def rolling(x):
        sums = np.vstack((np.zeros((1, x.shape[1])), np.cumsum(x, axis=0)))
        return sums[window:] - sums[:-window]
    sums = rolling(b)
    squares = rolling(b*b)
    norms = np.sqrt(np.maximum(0, (squares-sums*sums/window).sum(axis=1)))
    rms = np.sqrt(np.maximum(0, squares.sum(axis=1)/(window*a.shape[1])))
    rms_a = np.sqrt(np.mean(a*a))
    with np.errstate(divide="ignore", invalid="ignore"):
        corr = np.clip(dots/(norm*norms), -1, 1)
        db = np.abs(20*np.log10(rms_a/rms))
    scores = 1-corr+db/8.686
    valid = (norms >= 1e-10) & (rms >= minimum_rms) & (corr >= min_correlation) & (db <= 3)
    if not np.any(valid):
        return None
    k = int(np.argmin(np.where(valid, scores, np.inf)))
    return (float(scores[k]), int(begin), int(lower+k), float(corr[k]), float(db[k]))


def analyze_loop(
    path,
    start_frame=0,
    min_loop_seconds=0.9,
    crossfade_ms=150,
    min_correlation=0.65
):

    result = {
        "loop_status": "undetermined",
        "loop_start": None,
        "loop_end": None,
        "loop_crossfade": None,
        "correlation": None,
        "level_difference_db": None,
        "score": None,
        "error": None
    }

    try:
        if not 0 < min_loop_seconds:
            raise ValueError("Invalid loop duration")

        if not 0 < crossfade_ms:
            raise ValueError("Invalid crossfade")

        if not 0 <= min_correlation <= 1:
            raise ValueError("Invalid correlation")

        audio, sr = sf.read(
            str(path),
            dtype="float32",
            always_2d=True
        )

        frames = len(audio)

        if not 0 <= start_frame < frames:
            raise ValueError("Invalid start frame")

        if not np.all(np.isfinite(audio)):
            raise ValueError("Invalid audio values")

        peak = float(np.max(np.abs(audio)))

        if peak < 1e-6:
            result["loop_status"] = "silent"
            return result

        crossfade = max(
            1, round(sr * crossfade_ms / 1000)
        )

        window = max(1, round(sr * 0.1))

        minimum = max(
            round(sr * min_loop_seconds),
            crossfade * 2
        )

        step = max(1.0, sr * 0.025)

        search_start = max(
            start_frame + round(sr * 0.65),
            crossfade + window
        )

        start_limit = int(frames * 0.48)
        end_limit = int(frames * 0.82)

        if search_start + minimum >= end_limit:
            result["loop_status"] = "too_short"
            return result

        # Reject quiet regions and strong decays.
        reference = audio[start_frame:]

        reference_rms = float(
            np.sqrt(np.mean(reference ** 2))
        )

        minimum_rms = reference_rms * 0.25

        candidates = []

        position_count = int(
            np.ceil((end_limit - search_start) / step)
        )

        for index in range(position_count):

            position = search_start + round(index * step)

            if position >= end_limit:
                break

            offset = position - crossfade

            segment = audio[
                offset - window:offset
            ].astype(np.float64)

            if len(segment) != window:
                continue

            rms = float(
                np.sqrt(np.mean(segment ** 2))
            )

            if rms < minimum_rms:
                continue

            centered = segment - np.mean(
                segment, axis=0
            )

            norm = float(
                np.linalg.norm(centered)
            )

            if norm < 1e-10:
                continue

            candidates.append((
                position,
                centered.ravel() / norm,
                rms
            ))

        if not candidates:
            result["loop_status"] = "no_candidate"
            return result

        positions = np.array([
            item[0] for item in candidates
        ])

        vectors = np.stack([
            item[1] for item in candidates
        ])

        levels = np.array([
            item[2] for item in candidates
        ])

        correlations = vectors @ vectors.T

        best = None

        for i, begin in enumerate(positions):

            if begin > start_limit:
                break

            for j in range(i + 1, len(positions)):

                end = positions[j]

                if end - begin < minimum:
                    continue

                correlation = float(
                    correlations[i, j]
                )

                if correlation < min_correlation:
                    continue

                level_db = abs(
                    20 * np.log10(
                        levels[i] / levels[j]
                    )
                )

                if level_db > 3.0:
                    continue

                # Prefer similar waveforms and levels.
                score = (
                    1.0 - correlation
                    + level_db / 8.686
                )

                if best is None or score < best[0]:
                    best = (
                        score,
                        int(begin),
                        int(end),
                        correlation,
                        float(level_db)
                    )

        # Preserve successful coarse searches; refine only rejected searches.
        if best is None:
            radius = int(np.ceil(step / 2))
            for begin in positions:
                if begin > start_limit:
                    break
                for end in positions:
                    lower = max(int(begin)+minimum, int(end)-radius)
                    upper = min(end_limit-1, int(end)+radius)
                    if lower > upper:
                        continue
                    refined = _refine_end(audio, int(begin), int(end), lower,
                                          upper, crossfade, window,
                                          minimum_rms, min_correlation)
                    if refined is not None and (best is None or refined[0] < best[0]):
                        best = refined

        if best is None:
            result["loop_status"] = "review_required"
            return result

        score, begin, end, correlation, level_db = best

        result.update({
            "loop_status": "candidate",
            "loop_start": begin,
            "loop_end": end,
            "loop_crossfade": crossfade,
            "correlation": round(correlation, 6),
            "level_difference_db": round(level_db, 4),
            "score": round(score, 6),
            "loop_duration_seconds": round(
                (end - begin) / sr, 4
            )
        })

    except Exception as exc:
        result["loop_status"] = "error"
        result["error"] = str(exc)

    return result
