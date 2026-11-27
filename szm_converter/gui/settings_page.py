"""Graphical application preferences."""

from PySide6.QtCore import Signal

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QFrame,
    QCheckBox,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QMessageBox
)


class SettingsPage(QWidget):

    changed = Signal()

    def __init__(self, settings, version, parent=None):

        super().__init__(parent)

        self.settings = settings
        self.checkboxes = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)

        layout = QVBoxLayout(content)
        layout.setSpacing(12)

        heading = QLabel("Settings")
        heading.setObjectName("Heading")
        layout.addWidget(heading)

        subtitle = QLabel(
            "Application and conversion preferences."
        )
        subtitle.setObjectName("Muted")
        layout.addWidget(subtitle)

        general = self.panel(layout, "General")

        self.add_preference(
            general,
            "preferences/remember_geometry",
            "Remember window size and position"
        )

        self.add_preference(
            general,
            "preferences/remember_source",
            "Remember last source folder"
        )

        self.add_preference(
            general,
            "preferences/remember_destination",
            "Remember last destination folder"
        )

        export = self.panel(
            layout, "Export preferences"
        )

        self.add_preference(
            export,
            "export/remember_package",
            "Remember DSLibrary package preference"
        )

        report = QCheckBox(
            "Always generate conversion reports"
        )
        report.setChecked(True)
        report.setEnabled(False)
        export.addWidget(report)

        notice = QLabel(
            "Sustain and Tuned require explicit "
            "selection for each instrument."
        )
        notice.setWordWrap(True)
        notice.setObjectName("Muted")
        export.addWidget(notice)

        safety = self.panel(layout, "Safety")

        for text in (
            "Original files protected",
            "No overwriting",
            "SHA-256 integrity verification",
            "Explicit tuning approval"
        ):
            item = QLabel(text)
            item.setObjectName("Success")
            safety.addWidget(item)

        about = self.panel(layout, "About")

        about.addWidget(QLabel(
            "SZM Library Converter"
        ))
        about.addWidget(QLabel(f"Version {version}"))
        about.addWidget(QLabel(
            "Open Source Sample Conversion"
        ))
        about.addWidget(QLabel(
            "Python | PySide6 | Linux"
        ))

        buttons = QHBoxLayout()

        reset = QPushButton("Restore Defaults")
        reset.clicked.connect(self.restore_defaults)
        buttons.addWidget(reset)

        save = QPushButton("Save Settings")
        save.setObjectName("Primary")
        save.clicked.connect(self.save)
        buttons.addWidget(save)

        layout.addLayout(buttons)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        layout.addStretch()

        self.reload()

    def panel(self, layout, title):

        panel = QFrame()
        panel.setObjectName("Panel")

        inner = QVBoxLayout(panel)
        inner.setContentsMargins(16, 16, 16, 16)

        heading = QLabel(title)
        heading.setStyleSheet(
            "color: #d3ae6b; font-weight: bold;"
        )

        inner.addWidget(heading)
        layout.addWidget(panel)

        return inner

    def add_preference(self, layout, key, title):

        checkbox = QCheckBox(title)
        self.checkboxes[key] = checkbox
        layout.addWidget(checkbox)

    def reload(self):

        for key, checkbox in self.checkboxes.items():
            checkbox.setChecked(
                self.settings.preference(key)
            )

    def save(self):

        for key, checkbox in self.checkboxes.items():
            self.settings.set_preference(
                key, checkbox.isChecked()
            )

        if self.settings.sync():
            self.status.setText("Settings saved.")
            self.changed.emit()
        else:
            self.status.setText(
                "Unable to save settings."
            )

    def restore_defaults(self):

        answer = QMessageBox.question(
            self,
            "Restore Defaults",
            "Restore default application preferences "
            "and forget saved folders?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.settings.restore_defaults()
        self.reload()

        if self.settings.sync():
            self.status.setText(
                "Default settings restored."
            )
            self.changed.emit()
        else:
            self.status.setText(
                "Unable to restore settings."
            )
