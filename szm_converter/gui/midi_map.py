"""Visual MIDI region mapping."""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


NOTES = [
    "C", "C#", "D", "D#", "E", "F",
    "F#", "G", "G#", "A", "A#", "B"
]


def note_name(midi):
    return f"{NOTES[midi % 12]}{midi // 12 - 1}"


class MidiMap(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.zones = []
        self.setMinimumHeight(260)

    def set_zones(self, zones):
        self.zones = list(zones)
        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(), QColor("#181b20")
        )

        if not self.zones:

            painter.setPen(QColor("#9299a3"))

            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "No confirmed MIDI mapping available"
            )

            return

        low = min(z["lo_note"] for z in self.zones)
        high = max(z["hi_note"] for z in self.zones)

        count = high - low + 1

        left = 44
        top = 16
        width = max(1, self.width() - left - 12)
        height = max(1, self.height() - 70)

        step = width / count

        painter.setPen(QPen(QColor("#363b43")))

        for velocity in (1, 32, 64, 96, 127):

            y = top + height * (128 - velocity) / 127

            painter.drawLine(
                int(left), int(y),
                int(left + width), int(y)
            )

            painter.setPen(QColor("#9299a3"))

            painter.drawText(
                4, int(y + 4), str(velocity)
            )

            painter.setPen(QColor("#363b43"))

        for zone in self.zones:

            x = left + (zone["lo_note"] - low) * step

            w = (
                zone["hi_note"] - zone["lo_note"] + 1
            ) * step

            y = top + height * (
                127 - zone["hi_vel"]
            ) / 127

            h = height * (
                zone["hi_vel"] - zone["lo_vel"] + 1
            ) / 127

            middle = (
                zone["lo_vel"] + zone["hi_vel"]
            ) / 2

            if middle <= 42:
                color = QColor("#6289b5")
            elif middle <= 84:
                color = QColor("#609b7e")
            else:
                color = QColor("#b99a61")

            color.setAlpha(190)

            rect = QRectF(
                x + 0.5,
                y + 0.5,
                max(0.5, w - 1),
                max(0.5, h - 1)
            )

            painter.fillRect(rect, color)
            painter.setPen(QColor("#181b20"))
            painter.drawRect(rect)

        key_top = top + height + 5

        for midi in range(low, high + 1):

            x = left + (midi - low) * step

            black = midi % 12 in (1, 3, 6, 8, 10)

            color = QColor(
                "#30343a" if black else "#e5e7eb"
            )

            rect = QRectF(
                x, key_top, step, 30
            )

            painter.fillRect(rect, color)
            painter.setPen(QColor("#555960"))
            painter.drawRect(rect)

            if step >= 28 or midi % 12 == 0:

                painter.setPen(QColor("#9299a3"))

                painter.drawText(
                    QRectF(x, key_top + 32, step, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    note_name(midi)
                )
