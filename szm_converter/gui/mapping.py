"""Read-only graphical mapping page."""

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView
)

from .midi_map import MidiMap, note_name


class MappingPage(QWidget):

    def __init__(self, parent=None):

        super().__init__(parent)

        layout = QVBoxLayout(self)

        heading = QLabel("MIDI Mapping")
        heading.setObjectName("Heading")

        layout.addWidget(heading)

        self.summary = QLabel(
            "Waiting for confirmed mapping"
        )

        self.summary.setObjectName("Muted")
        self.summary.setWordWrap(True)

        layout.addWidget(self.summary)

        self.map = MidiMap()
        layout.addWidget(self.map)

        self.table = QTableWidget()

        self.table.setColumnCount(7)

        self.table.setHorizontalHeaderLabels([
            "Sample",
            "Root",
            "Notes",
            "Velocity",
            "Start",
            "Tune (ct)",
            "MIDI"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setAlternatingRowColors(True)

        self.table.verticalHeader().setVisible(False)

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )

        self.table.setStyleSheet("""
            QTableWidget {
                background: #24282f;
                alternate-background-color: #202329;
                gridline-color: #363b43;
                border: 1px solid #363b43;
            }

            QHeaderView::section {
                background: #30353d;
                color: #d3ae6b;
                padding: 8px;
                border: none;
            }

            QTableWidget::item:selected {
                background: #514a3e;
                color: #ffffff;
            }
        """)

        layout.addWidget(self.table, 1)

    def clear(self):

        self.map.set_zones([])
        self.table.setRowCount(0)

        self.summary.setText(
            "Waiting for confirmed mapping"
        )

    def set_zones(self, zones):

        self.clear()

        if not zones:
            return

        self.map.set_zones(zones)

        notes = {
            note
            for z in zones
            for note in range(
                z["lo_note"], z["hi_note"] + 1
            )
        }

        samples = {z["file"] for z in zones}

        self.summary.setText(
            f"{len(zones)} regions | "
            f"{len(samples)} unique samples | "
            f"{len(notes)} mapped notes | "
            f"MIDI {min(notes)}-{max(notes)}"
        )

        self.table.setRowCount(len(zones))

        for row, zone in enumerate(zones):

            values = [
                zone["file"],
                note_name(zone["root_note"]),
                (
                    f"{note_name(zone['lo_note'])} - "
                    f"{note_name(zone['hi_note'])}"
                ),
                f"{zone['lo_vel']}-{zone['hi_vel']}",
                str(zone.get("start", 0)),
                f"{zone.get('tune_cents', 0):+.2f}",
                str(zone["root_note"])
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                if column:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                    )

                self.table.setItem(row, column, item)
