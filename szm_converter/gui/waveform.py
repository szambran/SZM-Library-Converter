"""Read-only waveform and sustain loop preview."""

import numpy as np
import soundfile as sf

from PySide6.QtCore import Qt, QRectF, QLineF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class WaveformWidget(QWidget):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setMinimumHeight(155)

        self.minimum = None
        self.maximum = None
        self.sample = None
        self.message = "Select a sample to preview its waveform"

    def clear(self, message=None):

        self.minimum = None
        self.maximum = None
        self.sample = None

        self.message = (
            message or
            "Select a sample to preview its waveform"
        )

        self.update()

    def load_sample(self, path, sample):

        self.clear()

        try:

            with sf.SoundFile(str(path), "r") as audio:

                frames = audio.frames
                rate = audio.samplerate

                if frames <= 0:
                    raise ValueError("Empty audio file")

                if (
                    frames != sample["frames"]
                    or rate != sample["sample_rate"]
                ):
                    raise ValueError(
                        "Audio metadata changed since analysis"
                    )

                block_size = max(
                    1, (frames + 1199) // 1200
                )

                minimum = []
                maximum = []

                for block in audio.blocks(
                    blocksize=block_size,
                    dtype="float32",
                    always_2d=True
                ):

                    if not np.all(np.isfinite(block)):
                        raise ValueError("Invalid audio values")

                    minimum.append(float(np.min(block)))
                    maximum.append(float(np.max(block)))

            self.minimum = np.asarray(minimum)
            self.maximum = np.asarray(maximum)
            self.sample = dict(sample)

        except Exception as exc:

            self.clear(f"Preview unavailable: {exc}")

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(), QColor("#14171b")
        )

        if self.sample is None:

            painter.setPen(QColor("#9299a3"))

            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                self.message
            )

            return

        sample = self.sample

        frames = sample["frames"]
        rate = sample["sample_rate"]
        duration = frames / rate

        left = 12.0
        right = float(self.width() - 12)
        top = 27.0
        bottom = float(self.height() - 24)

        width = right - left
        height = bottom - top
        center = top + height / 2

        def position(frame):

            return left + width * frame / frames

        painter.setPen(QColor("#d3ae6b"))

        painter.drawText(
            QRectF(left, 3, width, 20),
            Qt.AlignmentFlag.AlignLeft,
            sample["file"]
        )

        candidate = (
            sample.get("loop_status") == "candidate"
        )

        if candidate:

            begin = sample["loop_start"]
            end = sample["loop_end"]
            crossfade = sample["loop_crossfade"]

            painter.fillRect(
                QRectF(
                    position(begin),
                    top,
                    position(end) - position(begin),
                    height
                ),
                QColor(115, 184, 149, 35)
            )

            for point in (begin, end):

                painter.fillRect(
                    QRectF(
                        position(point - crossfade),
                        top,
                        position(point)
                        - position(point - crossfade),
                        height
                    ),
                    QColor(115, 184, 149, 65)
                )

        # Time grid.

        painter.setPen(
            QPen(QColor("#363b43"), 1)
        )

        for index in range(6):

            x = left + width * index / 5

            painter.drawLine(
                QLineF(x, top, x, bottom)
            )

        painter.drawLine(
            QLineF(left, center, right, center)
        )

        # Real audio amplitude envelope.

        peak = max(
            1.0,
            float(np.max(np.abs(self.minimum))),
            float(np.max(np.abs(self.maximum)))
        )

        scale = height * 0.46 / peak

        painter.setPen(
            QPen(QColor("#d3ae6b"), 1)
        )

        count = len(self.minimum)

        for index in range(count):

            x = left + width * (
                index + 0.5
            ) / count

            painter.drawLine(
                QLineF(
                    x,
                    center - self.maximum[index] * scale,
                    x,
                    center - self.minimum[index] * scale
                )
            )

        # Optimized sample start.

        start = sample["suggested_start"]

        painter.setPen(
            QPen(QColor("#6e9fd5"), 2)
        )

        x = position(start)

        painter.drawLine(
            QLineF(x, top, x, bottom)
        )

        # Sustain boundaries.

        if candidate:

            painter.setPen(
                QPen(QColor("#73b895"), 2)
            )

            for frame in (begin, end):

                x = position(frame)

                painter.drawLine(
                    QLineF(x, top, x, bottom)
                )

        # Time labels.

        painter.setPen(QColor("#9299a3"))

        for index in range(6):

            x = left + width * index / 5
            seconds = duration * index / 5

            label_width = 60.0

            label_x = max(
                left,
                min(
                    x - label_width / 2,
                    right - label_width
                )
            )

            painter.drawText(
                QRectF(
                    label_x,
                    bottom + 3,
                    label_width,
                    18
                ),
                Qt.AlignmentFlag.AlignCenter,
                f"{seconds:.2f} s"
            )
