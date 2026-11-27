"""Graphical tuning indicator for SZM Library Converter."""

import math

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QFont
from PySide6.QtWidgets import QWidget


class TuningMeter(QWidget):

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setMinimumHeight(190)

        self.sample = None

    def clear(self):

        self.sample = None
        self.update()

    def set_sample(self, sample):

        self.sample = dict(sample)
        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(),
            QColor("#14171b")
        )

        width = self.width()
        height = self.height()

        gold = QColor("#d3ae6b")
        green = QColor("#73b895")
        muted = QColor("#9299a3")

        if self.sample is None:

            painter.setPen(muted)

            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Select a sample to inspect tuning"
            )

            return

        sample = self.sample

        value = sample.get("consensus_cents")
        midi = sample.get("mapped_midi")

        action = sample.get("action", "review")

        filename = sample.get("file", "")

        painter.setPen(gold)

        painter.drawText(
            QRectF(8, 4, width - 16, 20),
            Qt.AlignmentFlag.AlignCenter,
            f"{filename} | MIDI {midi}"
        )

        cx = width / 2
        cy = height - 58

        radius = min(
            width * 0.40,
            height - 94
        )

        def point(angle, distance):

            return QPointF(
                cx + math.cos(angle) * distance,
                cy + math.sin(angle) * distance
            )

        for index in range(41):

            cents = -50 + index * 2.5

            angle = (
                math.pi
                + index * math.pi / 40
            )

            major = index % 10 == 0

            color = (
                green
                if abs(cents) <= 10
                else muted
            )

            painter.setPen(
                QPen(color, 2 if major else 1)
            )

            painter.drawLine(
                point(angle, radius),
                point(
                    angle,
                    radius - (14 if major else 7)
                )
            )

            if major:

                position = point(
                    angle, radius - 27
                )

                label = (
                    "0" if cents == 0
                    else f"{cents:+.0f}"
                )

                painter.setPen(color)

                painter.drawText(
                    QRectF(
                        position.x() - 20,
                        position.y() - 9,
                        40, 18
                    ),
                    Qt.AlignmentFlag.AlignCenter,
                    label
                )

        valid = (
            type(value) in (int, float)
            and math.isfinite(value)
        )

        if valid:

            limited = max(-50, min(50, value))

            angle = (
                math.pi
                + (limited + 50) * math.pi / 100
            )

            painter.setPen(QPen(gold, 3))

            painter.drawLine(
                QPointF(cx, cy),
                point(angle, radius - 8)
            )

            painter.setBrush(gold)

            painter.drawEllipse(
                QPointF(cx, cy), 5, 5
            )

            reading = f"{value:+.3f} cents"

        else:

            reading = "No reliable consensus"

        painter.setPen(gold)

        font = QFont(painter.font())
        font.setBold(True)
        font.setPointSize(13)
        painter.setFont(font)

        painter.drawText(
            QRectF(0, cy + 10, width, 24),
            Qt.AlignmentFlag.AlignCenter,
            reading
        )

        font.setBold(False)
        font.setPointSize(9)
        painter.setFont(font)

        if action == "propose":

            correction = sample.get(
                "suggested_correction_cents", 0
            )

            message = (
                f"Proposed correction: "
                f"{correction:+.3f} cents"
            )

            painter.setPen(gold)

        elif action == "preserve_expression":

            message = "Preserve natural expression"
            painter.setPen(green)

        elif action == "preserve":

            message = "Preserve original tuning"
            painter.setPen(green)

        else:

            message = "Manual review required"
            painter.setPen(muted)

        painter.drawText(
            QRectF(0, height - 23, width, 20),
            Qt.AlignmentFlag.AlignCenter,
            message
        )
