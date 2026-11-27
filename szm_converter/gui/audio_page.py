"""Audio processing and sustain analysis page."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView
)


class AudioPage(QWidget):

    requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.available = False
        self.busy = False

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        heading = QLabel("Audio Processing")
        heading.setObjectName("Heading")
        layout.addWidget(heading)

        subtitle = QLabel(
            "Sample starts and sustain loop analysis"
        )
        subtitle.setObjectName("Muted")
        layout.addWidget(subtitle)

        panel = QFrame()
        panel.setObjectName("Panel")

        form = QVBoxLayout(panel)
        form.setContentsMargins(16, 16, 16, 16)

        self.summary = QLabel(
            "Waiting for confirmed acoustic mapping"
        )
        self.summary.setWordWrap(True)
        form.addWidget(self.summary)

        settings = QLabel(
            "Preroll: 40 ms | Crossfade: 150 ms\n"
            "Minimum loop: 0.9 s | Correlation: 0.65"
        )
        settings.setObjectName("Muted")
        settings.setWordWrap(True)
        form.addWidget(settings)

        self.analyze = QPushButton(
            "Analyze Sustain Loops"
        )
        self.analyze.setObjectName("Primary")
        self.analyze.setFixedHeight(40)
        self.analyze.clicked.connect(
            self.requested.emit
        )

        form.addWidget(self.analyze)
        layout.addWidget(panel)

        self.table = QTableWidget(0, 7)

        self.table.setHorizontalHeaderLabels([
            "Sample",
            "Start ms",
            "Loop start",
            "Loop end",
            "Duration s",
            "Correlation",
            "Status"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        header.setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.table, 1)

        self.refresh()

    def refresh(self):

        self.analyze.setEnabled(
            self.available and not self.busy
        )

    def clear(self):

        self.available = False
        self.table.setRowCount(0)

        self.summary.setText(
            "Waiting for confirmed acoustic mapping"
        )

        self.refresh()

    def set_available(self, available):

        self.available = available

        if available:
            self.summary.setText(
                "Acoustic mapping ready | "
                "Sustain analysis available"
            )

        self.refresh()

    def set_busy(self, busy):

        self.busy = busy
        self.refresh()

    def set_result(self, result):

        summary = result["summary"]
        samples = result["samples"]

        self.table.setRowCount(len(samples))

        def display(value):
            return "-" if value is None else str(value)

        for row, sample in enumerate(samples):

            values = [
                sample["file"],
                f"{1000 * sample['suggested_start'] / sample['sample_rate']:.2f}",
                display(sample.get("loop_start")),
                display(sample.get("loop_end")),
                display(sample.get("loop_duration_seconds")),
                display(sample.get("correlation")),
                sample["loop_status"]
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)
                self.table.setItem(row, column, item)

        status = (
            "Ready for Sustain"
            if summary["ready_for_sustain"]
            else "Review required"
        )

        self.summary.setText(
            f"Samples: {summary['analyzed_samples']} | "
            f"Candidates: {summary['loop_candidates']} | "
            f"Review: {summary['review_items']}\n"
            f"SHA-256 verified: "
            f"{result['integrity']['checked']} files | "
            f"{status}"
        )
