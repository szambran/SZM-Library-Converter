"""Graphical tuning analysis page."""

import math

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView
)

from szm_converter.gui.tuning_meter import TuningMeter


class TuningPage(QWidget):

    requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.available = False
        self.busy = False
        self.result = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        heading = QLabel("Tuning Analysis")
        heading.setObjectName("Heading")

        subtitle = QLabel(
            "Acoustic pitch and tuning consensus"
        )
        subtitle.setObjectName("Muted")

        layout.addWidget(heading)
        layout.addWidget(subtitle)

        panel = QFrame()
        panel.setObjectName("Panel")

        controls = QVBoxLayout(panel)
        controls.setContentsMargins(12, 12, 12, 12)

        engines = QLabel(
            "pYIN + FFT + Temporal analysis"
        )
        engines.setObjectName("Muted")

        self.summary = QLabel(
            "Waiting for confirmed acoustic mapping"
        )
        self.summary.setWordWrap(True)

        self.analyze = QPushButton("Analyze Tuning")
        self.analyze.setObjectName("Primary")
        self.analyze.setFixedHeight(40)

        self.analyze.clicked.connect(
            lambda: self.requested.emit()
        )

        controls.addWidget(engines)
        controls.addWidget(self.summary)
        controls.addWidget(self.analyze)

        layout.addWidget(panel)

        self.meter = TuningMeter()
        self.meter.setFixedHeight(210)

        layout.addWidget(self.meter)

        self.table = QTableWidget(0, 9)

        self.table.setHorizontalHeaderLabels([
            "Sample",
            "MIDI",
            "pYIN ct",
            "FFT ct",
            "Temporal ct",
            "Consensus ct",
            "Correction ct",
            "Contour",
            "Decision"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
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

        self.table.currentCellChanged.connect(
            self.select_sample
        )

        layout.addWidget(self.table, 1)

        self.reason = QLabel(
            "Select a sample to inspect its decision"
        )

        self.reason.setObjectName("Muted")
        self.reason.setWordWrap(True)

        layout.addWidget(self.reason)

        self.refresh()

    def refresh(self):

        self.analyze.setEnabled(
            self.available and not self.busy
        )

    def set_available(self, available):

        self.available = bool(available)

        if not self.available:
            self.clear()
        elif self.result is None:
            self.summary.setText(
                "Acoustic mapping ready | "
                "Tuning analysis available"
            )

        self.refresh()

    def set_busy(self, busy):

        self.busy = bool(busy)
        self.refresh()

    def clear_results(self):

        self.result = None
        self.table.setRowCount(0)
        self.meter.clear()

        self.reason.setText(
            "Select a sample to inspect its decision"
        )

    def clear(self):

        self.available = False
        self.clear_results()

        self.summary.setText(
            "Waiting for confirmed acoustic mapping"
        )

        self.refresh()

    @staticmethod
    def format_cents(value):

        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
        ):
            return "-"

        return f"{value:+.3f}"

    def set_result(self, result):

        self.clear_results()

        self.result = result

        samples = result["samples"]
        summary = result["summary"]
        integrity = result["integrity"]

        self.table.setRowCount(len(samples))

        colors = {
            "preserve": "#73b895",
            "preserve_expression": "#73b895",
            "propose": "#d3ae6b",
            "review": "#e5a65b",
            "mandatory_review": "#df7777"
        }

        for row, sample in enumerate(samples):

            action = sample["action"]

            values = [
                sample["file"],
                str(sample["mapped_midi"]),
                self.format_cents(
                    sample.get("pyin_cents")
                ),
                self.format_cents(
                    sample.get("fine_cents")
                ),
                self.format_cents(
                    sample.get("temporal_cents")
                ),
                self.format_cents(
                    sample.get("consensus_cents")
                ),
                self.format_cents(
                    sample.get("suggested_correction_cents")
                ) if action == "propose" else "-",
                sample.get("temporal_status") or "-",
                action
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                if column == 8:

                    item.setForeground(
                        QColor(
                            colors.get(action, "#9299a3")
                        )
                    )

                self.table.setItem(
                    row, column, item
                )

        self.summary.setText(
            f"Samples: {summary['analyzed_samples']} | "
            f"Preserve: {summary['preserve']} | "
            f"Propose: {summary['propose']} | "
            f"Review: {summary['review']}\n"
            f"SHA-256 verified: {integrity['checked']} files | "
            f"Corrections applied: "
            f"{summary['corrections_applied']}"
        )

        if samples:

            self.table.setCurrentCell(0, 0)
            self.select_sample(0, 0, -1, -1)

    def select_sample(
        self, row, column, previous_row, previous_column
    ):

        if self.result is None:

            self.meter.clear()
            return

        samples = self.result["samples"]

        if not 0 <= row < len(samples):

            self.meter.clear()
            return

        sample = samples[row]

        self.meter.set_sample(sample)

        self.reason.setText(
            f"Decision: {sample['action']} | "
            f"{sample.get('reason') or '-'}"
        )
