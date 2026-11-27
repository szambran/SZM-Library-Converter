"""Graphical library export page."""

from pathlib import Path

from PySide6.QtCore import Signal

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QFileDialog,
    QPlainTextEdit
)


class ExportPage(QWidget):

    requested = Signal(object, object, bool, bool, bool)

    def __init__(self, parent=None, *, settings=None):

        super().__init__(parent)

        self.settings = settings

        self.source = None
        self.busy = False
        self.sustain_available = False
        self.tuned_available = False
        self.approved_count = 0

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

        heading = QLabel("Export Library")
        heading.setObjectName("Heading")
        layout.addWidget(heading)

        subtitle = QLabel(
            "Convert instruments to Decent Sampler"
        )
        subtitle.setObjectName("Muted")
        layout.addWidget(subtitle)

        panel = QFrame()
        panel.setObjectName("Panel")

        form = QVBoxLayout(panel)
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(8)

        form.addWidget(QLabel("Instrument"))

        self.instrument = QLabel(
            "No confirmed instrument mapping"
        )
        self.instrument.setWordWrap(True)
        form.addWidget(self.instrument)

        form.addWidget(QLabel("Destination folder"))

        row = QHBoxLayout()

        self.destination = QLineEdit()
        self.destination.setReadOnly(True)
        self.destination.setFixedHeight(40)
        self.destination.setPlaceholderText(
            "Select destination folder"
        )
        row.addWidget(self.destination, 1)

        self.browse = QPushButton("Browse...")
        self.browse.setFixedHeight(40)
        self.browse.setMinimumWidth(110)
        self.browse.clicked.connect(self.browse_folder)
        row.addWidget(self.browse)

        form.addLayout(row)
        form.addSpacing(8)

        form.addWidget(QLabel("Export format"))

        self.preset = preset = QCheckBox("Decent Sampler preset")
        preset.setChecked(True)
        preset.setEnabled(False)
        form.addWidget(preset)

        self.sustain = QCheckBox("Include Sustain preset")
        self.sustain.setChecked(False)
        self.sustain.setEnabled(False)
        form.addWidget(self.sustain)

        self.tuned = QCheckBox("Include Tuned preset")
        self.tuned.setChecked(False)
        self.tuned.setEnabled(False)
        form.addWidget(self.tuned)

        self.tuned_summary = QLabel(
            "No approved tuning corrections"
        )
        self.tuned_summary.setObjectName("Muted")
        form.addWidget(self.tuned_summary)

        self.package = QCheckBox("DSLibrary package")
        self.package.setChecked(
            self.settings.package_enabled()
            if self.settings is not None
            else True
        )
        self.package.toggled.connect(
            self.remember_package
        )
        form.addWidget(self.package)

        report = QCheckBox("Conversion report")
        report.setChecked(True)
        report.setEnabled(False)
        form.addWidget(report)

        protection = QLabel(
            "Non-destructive conversion | No overwriting"
        )
        protection.setObjectName("Success")
        protection.setWordWrap(True)
        form.addWidget(protection)

        panel.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Fixed
        )
        layout.addWidget(panel)

        self.convert = QPushButton("Convert Library")
        self.convert.setObjectName("Primary")
        self.convert.clicked.connect(self.request_export)
        layout.addWidget(self.convert)

        self.result = QPlainTextEdit()
        self.result.setReadOnly(True)
        self.result.setMinimumHeight(120)
        self.result.setPlaceholderText(
            "Conversion results will appear here"
        )
        layout.addWidget(self.result, 1)

        self.refresh()

    def refresh(self):

        self.convert.setEnabled(
            not self.busy
            and self.source is not None
            and bool(self.destination.text())
        )

        self.browse.setEnabled(not self.busy)
        self.package.setEnabled(not self.busy)

        self.sustain.setEnabled(
            self.sustain_available
            and self.source is not None
            and not self.busy
        )

        self.tuned.setEnabled(
            self.tuned_available
            and self.source is not None
            and not self.busy
        )

    def set_tuned_available(self, count):

        self.approved_count = count
        self.tuned_available = count > 0

        self.tuned.setChecked(False)

        self.tuned_summary.setText(
            f"{count} approved tuning corrections"
            if count else
            "No approved tuning corrections"
        )

        self.refresh()

    def set_sustain_available(self, available):

        self.sustain_available = bool(available)

        if not available:
            self.sustain.setChecked(False)

        self.refresh()

    def clear(self):

        self.set_tuned_available(0)
        self.set_sustain_available(False)

        self.preset.setText("Decent Sampler preset")

        self.source = None
        self.instrument.setText(
            "No confirmed instrument mapping"
        )
        self.result.clear()
        self.refresh()

    def set_source(self, source, acoustic=False):

        self.set_tuned_available(0)
        self.set_sustain_available(False)
        self.source = Path(source)
        if acoustic:
            self.instrument.setText(
                self.source.name + " | Acoustic mapping ready"
            )
            self.preset.setText("Natural and Fast presets")
        else:
            self.instrument.setText(self.source.stem)
            self.preset.setText("Decent Sampler preset")
        self.result.clear()
        self.refresh()

    def set_busy(self, busy):

        self.busy = busy
        self.refresh()

    def remember_package(self, enabled):

        if self.settings is not None:
            self.settings.remember_package(enabled)
            self.settings.sync()

    def reload_preferences(self):

        if self.settings is None:
            return

        previous = self.package.blockSignals(True)

        try:
            self.package.setChecked(
                self.settings.package_enabled()
            )
        finally:
            self.package.blockSignals(previous)

    def browse_folder(self):

        selected = QFileDialog.getExistingDirectory(
            self,
            "Select export destination",
            self.destination.text() or str(
                self.settings.directory("destination")
                if self.settings is not None
                else Path.home()
            )
        )

        if selected:
            self.destination.setText(selected)

            if self.settings is not None:
                self.settings.remember_directory(
                    "destination", selected
                )
                self.settings.sync()

        self.refresh()

    def request_export(self):

        if not self.convert.isEnabled():
            return

        self.requested.emit(
            self.source,
            Path(self.destination.text()),
            self.package.isChecked(),
            self.sustain.isChecked(),
            self.tuned.isChecked()
        )
