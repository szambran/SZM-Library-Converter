"""Graphical tuning analysis page."""

import math

from PySide6.QtCore import Signal, Qt, QSignalBlocker
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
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
    approvals_changed = Signal(object)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.available = False
        self.busy = False
        self.result = None
        self.approved_files = set()
        self.eligible_files = set()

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

        approval_controls = QHBoxLayout()

        self.approve_all = QPushButton("Approve All")
        self.clear_all = QPushButton("Clear All")

        self.approval_summary = QLabel(
            "Approved: 0/0"
        )
        self.approval_summary.setObjectName("Muted")

        self.approve_all.clicked.connect(
            self.approve_all_proposals
        )

        self.clear_all.clicked.connect(
            self.clear_approvals
        )

        approval_controls.addWidget(self.approve_all)
        approval_controls.addWidget(self.clear_all)
        approval_controls.addStretch()
        approval_controls.addWidget(self.approval_summary)

        layout.addLayout(approval_controls)

        self.table = QTableWidget(0, 10)

        self.table.setHorizontalHeaderLabels([
            "Sample",
            "MIDI",
            "pYIN ct",
            "FFT ct",
            "Temporal ct",
            "Consensus ct",
            "Correction ct",
            "Contour",
            "Decision",
            "Approve"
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

        self.table.itemChanged.connect(
            self.approval_changed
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

        editable = self.available and not self.busy

        self.approve_all.setEnabled(
            editable
            and bool(self.eligible_files - self.approved_files)
        )

        self.clear_all.setEnabled(
            editable and bool(self.approved_files)
        )

        with QSignalBlocker(self.table):

            for row in range(self.table.rowCount()):

                item = self.table.item(row, 9)

                if item is None:
                    continue

                filename = item.data(
                    Qt.ItemDataRole.UserRole
                )

                flags = (
                    Qt.ItemFlag.ItemIsEnabled
                    | Qt.ItemFlag.ItemIsSelectable
                )

                if editable and filename in self.eligible_files:
                    flags |= Qt.ItemFlag.ItemIsUserCheckable

                item.setFlags(flags)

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

        self.approved_files.clear()
        self.eligible_files.clear()

        self.result = None
        self.table.setRowCount(0)
        self.meter.clear()

        self.update_approval_summary()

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

        blocked = any(
            sample["action"] == "mandatory_review"
            for sample in samples
        )

        self.eligible_files = {
            sample["file"]
            for sample in samples
            if (
                not blocked
                and integrity["valid"] is True
                and sample["action"] == "propose"
                and type(sample.get(
                    "suggested_correction_cents"
                )) in (int, float)
                and math.isfinite(
                    sample["suggested_correction_cents"]
                )
                and 0 < abs(
                    sample["suggested_correction_cents"]
                ) <= 25
            )
        }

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

            approval = QTableWidgetItem()

            approval.setData(
                Qt.ItemDataRole.UserRole,
                sample["file"]
            )

            approval.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
            )

            if sample["file"] in self.eligible_files:

                approval.setCheckState(
                    Qt.CheckState.Unchecked
                )

            else:

                approval.setText("-")

            with QSignalBlocker(self.table):

                self.table.setItem(
                    row, 9, approval
                )

        self.update_approval_summary()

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

    def update_approval_summary(self):

        self.approval_summary.setText(
            f"Approved: {len(self.approved_files)}/"
            f"{len(self.eligible_files)}"
        )

        self.refresh()

        self.approvals_changed.emit(
            sorted(self.approved_files)
        )

    def approval_changed(self, item):

        if item.column() != 9:
            return

        filename = item.data(
            Qt.ItemDataRole.UserRole
        )

        if filename not in self.eligible_files:
            return

        if self.busy or not self.available:

            with QSignalBlocker(self.table):

                item.setCheckState(
                    Qt.CheckState.Checked
                    if filename in self.approved_files
                    else Qt.CheckState.Unchecked
                )

            return

        if item.checkState() == Qt.CheckState.Checked:

            self.approved_files.add(filename)

        else:

            self.approved_files.discard(filename)

        self.update_approval_summary()

    def apply_approval_selection(self, filenames):

        if self.busy or not self.available:
            return

        self.approved_files = (
            set(filenames) & self.eligible_files
        )

        with QSignalBlocker(self.table):

            for row in range(self.table.rowCount()):

                item = self.table.item(row, 9)

                if item is None:
                    continue

                filename = item.data(
                    Qt.ItemDataRole.UserRole
                )

                if filename not in self.eligible_files:
                    continue

                item.setCheckState(
                    Qt.CheckState.Checked
                    if filename in self.approved_files
                    else Qt.CheckState.Unchecked
                )

        self.update_approval_summary()

    def approve_all_proposals(self):

        self.apply_approval_selection(
            self.eligible_files
        )

    def clear_approvals(self):

        self.apply_approval_selection([])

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
