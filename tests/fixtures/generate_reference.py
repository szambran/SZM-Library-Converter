"""Generate original synthetic calibration samples."""

import json

from pathlib import Path

import numpy as np
import soundfile as sf


def main():

    destination = Path(
        "output/SZM-Reference-Source"
    )

    destination.mkdir(
        parents=True, exist_ok=False
    )

    sr = 44100
    duration = 4

    time = np.arange(sr * duration) / sr

    notes = [
        "C", "C#", "D", "D#", "E", "F",
        "F#", "G", "G#", "A", "A#", "B"
    ]

    layers = [
        ("Lo", -20, 0.25),
        ("Me", 0, 0.40),
        ("Hi", 20, 0.60)
    ]

    expected = []

    for midi in range(60, 72):

        reference = 440 * 2 ** (
            (midi - 69) / 12
        )

        note = notes[midi % 12]
        octave = midi // 12 - 1

        for layer, cents, amplitude in layers:

            frequency = reference * (
                2 ** (cents / 1200)
            )

            phase = 2 * np.pi * frequency * time

            audio = amplitude * (
                0.75 * np.sin(phase)
                + 0.18 * np.sin(2 * phase)
                + 0.07 * np.sin(3 * phase)
            )

            fade = int(sr * 0.05)

            audio[:fade] *= np.linspace(
                0, 1, fade
            )

            audio[-fade:] *= np.linspace(
                1, 0, fade
            )

            filename = (
                f"SZM_{layer}_{note}{octave}.wav"
            )

            sf.write(
                destination / filename,
                audio,
                sr,
                subtype="PCM_24"
            )

            expected.append({
                "file": filename,
                "midi": midi,
                "layer": layer,
                "expected_cents": cents,
                "expected_frequency_hz": frequency
            })

            print(filename, midi, cents)

    with (
        destination / "expected.json"
    ).open("x", encoding="utf-8") as file:

        json.dump(expected, file, indent=2)

    print()
    print("Generated samples:", len(expected))
    print("Source:", destination.resolve())


if __name__ == "__main__":
    main()
