"""SZM Library Converter desktop application."""

import sys
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QListWidget,
    QStackedWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QComboBox,
    QFileDialog,
    QProgressBar,
    QPlainTextEdit,
    QMessageBox
)

from .theme import STYLESHEET
from .settings import AppSettings
from .settings_page import SettingsPage
from .worker import Worker
from .backend import analyze_source
from .mapping import MappingPage
from .export_page import ExportPage
from .export_backend import export_library, export_acoustic
from .acoustic_backend import analyze_acoustic
from .audio_backend import analyze_audio
from .audio_page import AudioPage
from .tuning_backend import analyze_tuning
from .tuning_page import TuningPage
from .tuning_approval import prepare_approved_decisions


VERSION = "1.0.0"

ICON_PATH = (
    Path(__file__).resolve().parents[2]
    / "assets"
    / "szm-library-converter.svg"
)


def label(text, style=None):

    widget = QLabel(text)

    if style:
        widget.setObjectName(style)

    return widget


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.settings = AppSettings()

        self.source = None
        self.worker = None
        self.analysis_result = None
        self.audio_result = None
        self.tuning_result = None

        self.setWindowTitle(
            f"SZM Library Converter - v{VERSION}"
        )

        self.setWindowIcon(QIcon(str(ICON_PATH)))

        self.resize(1100, 720)
        self.setMinimumSize(850, 580)

        central = QWidget()
        self.setCentralWidget(central)

        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)

        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 24, 16, 16)

        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("background: transparent;")
        logo.setPixmap(
            QIcon(str(ICON_PATH)).pixmap(96, 96)
        )
        logo.setToolTip("SZM Library Converter")
        side.addWidget(logo)
        side.addWidget(label("Library Converter"))
        side.addWidget(label(
            "Sample Conversion Studio", "Muted"
        ))

        side.addSpacing(25)

        self.navigation = QListWidget()

        self.sections = [
            "01   Source",
            "02   Analysis",
            "03   Mapping",
            "04   Audio",
            "05   Tuning",
            "06   Export",
            "07   Settings"
        ]

        self.navigation.addItems(self.sections)

        side.addWidget(self.navigation, 1)

        side.addWidget(label(
            "Original files protected", "Success"
        ))

        side.addWidget(label(
            f"Linux / v{VERSION}", "Muted"
        ))

        layout.addWidget(sidebar)

        content = QWidget()
        right = QVBoxLayout(content)

        right.setContentsMargins(28, 24, 28, 20)
        right.setSpacing(16)

        right.addWidget(label(
            "SZM Library Converter", "Brand"
        ))

        right.addWidget(label(
            "Open Source Sample Conversion", "Muted"
        ))

        self.pages = QStackedWidget()

        self.pages.addWidget(self.source_page())

        descriptions = [
            (
                "Library Analysis",
                "Sample inventory and audio metadata."
            ),
            (
                "MIDI Mapping",
                "Note ranges and velocity layers."
            ),
            (
                "Audio Processing",
                "Sample starts and sustain loops."
            ),
            (
                "Tuning",
                "Pitch analysis and approved corrections."
            ),
            (
                "Export Library",
                "Decent Sampler presets and DSLibrary."
            ),
            (
                "Settings",
                "Application and conversion preferences."
            )
        ]

        self.pages.addWidget(self.analysis_page())

        self.mapping_page = MappingPage()
        self.pages.addWidget(self.mapping_page)

        self.audio_page = AudioPage()
        self.audio_page.requested.connect(self.start_audio)
        self.pages.addWidget(self.audio_page)

        self.tuning_page = TuningPage()
        self.tuning_page.requested.connect(self.start_tuning)
        self.pages.addWidget(self.tuning_page)

        self.export_page = ExportPage(settings=self.settings)
        self.export_page.requested.connect(self.start_export)
        self.pages.addWidget(self.export_page)

        self.tuning_page.approvals_changed.connect(
            self.tuning_approvals_changed
        )

        self.settings_page = SettingsPage(
            self.settings, VERSION
        )
        self.pages.addWidget(self.settings_page)

        self.settings_page.changed.connect(
            self.export_page.reload_preferences
        )

        right.addWidget(self.pages, 1)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFixedHeight(16)

        right.addWidget(self.progress)

        layout.addWidget(content, 1)

        self.navigation.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )

        self.navigation.setCurrentRow(0)

        geometry = self.settings.geometry()

        if not geometry.isEmpty():
            self.restoreGeometry(geometry)

        self.statusBar().showMessage(
            "Ready | Select a source library"
        )

    def source_page(self):

        page = QWidget()
        layout = QVBoxLayout(page)

        layout.setContentsMargins(0, 15, 0, 0)
        layout.setSpacing(16)

        layout.addWidget(label(
            "Source Library", "Heading"
        ))

        layout.addWidget(label(
            "Choose a sample directory or an SFZ instrument.",
            "Muted"
        ))

        panel = QFrame()
        panel.setObjectName("Panel")

        form = QVBoxLayout(panel)
        form.setContentsMargins(20, 20, 20, 20)
        form.setSpacing(14)

        form.addWidget(label("Conversion mode"))

        self.mode = QComboBox()

        self.mode.addItems([
            "Automatic sample mapping",
            "Import SFZ mapping"
        ])

        self.mode.currentIndexChanged.connect(
            self.reset_source
        )

        form.addWidget(self.mode)

        form.addWidget(label("Source location"))

        row = QHBoxLayout()

        self.source_field = QLineEdit()
        self.source_field.setReadOnly(True)

        self.source_field.setPlaceholderText(
            "No library selected"
        )

        browse = QPushButton("Browse...")
        browse.clicked.connect(self.browse_source)

        row.addWidget(self.source_field, 1)
        row.addWidget(browse)

        form.addLayout(row)

        self.source_info = label(
            "Waiting for source library", "Muted"
        )

        self.source_info.setWordWrap(True)

        form.addWidget(self.source_info)

        layout.addWidget(panel)

        info = QFrame()
        info.setObjectName("Panel")

        details = QVBoxLayout(info)
        details.setContentsMargins(20, 20, 20, 20)

        details.addWidget(label(
            "Non-destructive workflow", "Success"
        ))

        message = label(
            "Source files remain untouched. "
            "Converted instruments will be written "
            "to a separate output directory.",
            "Muted"
        )

        message.setWordWrap(True)
        details.addWidget(message)

        layout.addWidget(info)

        self.analyze_button = QPushButton(
            "Analyze Library"
        )

        self.analyze_button.setObjectName("Primary")
        self.analyze_button.setEnabled(False)

        self.analyze_button.clicked.connect(
            self.start_analysis
        )

        layout.addWidget(self.analyze_button)
        layout.addStretch()

        return page

    def placeholder_page(self, title, description):

        page = QWidget()
        layout = QVBoxLayout(page)

        layout.setContentsMargins(0, 15, 0, 0)

        layout.addWidget(label(title, "Heading"))
        layout.addWidget(label(description, "Muted"))

        panel = QFrame()
        panel.setObjectName("Panel")

        inner = QVBoxLayout(panel)

        message = label(
            "Module integration pending", "Muted"
        )

        message.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        inner.addWidget(message)

        layout.addWidget(panel, 1)

        return page

    def reset_source(self):

        self.clear_audio()

        self.export_page.clear()
        self.progress.setValue(0)

        self.mapping_page.clear()

        self.source = None
        self.analysis_result = None
        self.acoustic_button.setEnabled(False)
        self.acoustic_policy.setEnabled(False)
        self.acoustic_summary.setText("Acoustic analysis pending")
        self.analysis_view.clear()
        self.analyze_button.setEnabled(False)
        self.source_field.clear()

        self.source_info.setText(
            "Waiting for source library"
        )

        self.statusBar().showMessage(
            "Ready | Select a source library"
        )

    def browse_source(self):

        if self.mode.currentIndex() == 0:

            selected = QFileDialog.getExistingDirectory(
                self,
                "Select sample library",
                str(self.settings.directory("source"))
            )

        else:

            selected, _ = QFileDialog.getOpenFileName(
                self,
                "Select SFZ instrument",
                str(self.settings.directory("sfz")),
                "SFZ instruments (*.sfz)"
            )

        if not selected:
            return

        self.clear_audio()
        self.mapping_page.clear()
        self.export_page.clear()
        self.progress.setValue(0)
        self.source = Path(selected)

        if self.mode.currentIndex() == 0:
            self.settings.remember_directory(
                "source", self.source
            )
        else:
            self.settings.remember_directory(
                "sfz", self.source.parent
            )

        self.settings.sync()
        self.analysis_result = None
        self.acoustic_button.setEnabled(False)
        self.acoustic_policy.setEnabled(False)
        self.acoustic_summary.setText("Acoustic analysis pending")
        self.analysis_view.clear()
        self.analyze_button.setEnabled(True)

        self.source_field.setText(str(self.source))

        self.source_info.setText(
            f"Selected: {self.source.name}"
        )

        self.statusBar().showMessage(
            "Source selected | Ready for analysis"
        )



    def analysis_page(self):

        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addWidget(label(
            "Library Analysis", "Heading"
        ))

        layout.addWidget(label(
            "Source inventory and imported mapping",
            "Muted"
        ))

        self.acoustic_policy = QComboBox()
        self.acoustic_policy.addItem(
            "Strict - review alternatives", "strict"
        )
        self.acoustic_policy.addItem(
            "Prefer matching NDX files", "prefer-ndx"
        )
        self.acoustic_policy.currentIndexChanged.connect(
            self.mapping_policy_changed
        )
        self.acoustic_policy.setFixedHeight(40)
        self.acoustic_policy.setEnabled(False)
        layout.addWidget(self.acoustic_policy)

        self.acoustic_button = QPushButton(
            "Analyze Acoustic Pitch"
        )
        self.acoustic_button.setObjectName("Primary")
        self.acoustic_button.setFixedHeight(40)
        self.acoustic_button.setEnabled(False)
        self.acoustic_button.clicked.connect(
            self.start_acoustic
        )
        layout.addWidget(self.acoustic_button)

        self.acoustic_summary = label(
            "Acoustic analysis pending", "Muted"
        )
        self.acoustic_summary.setWordWrap(True)
        layout.addWidget(self.acoustic_summary)

        self.analysis_view = QPlainTextEdit()
        self.analysis_view.setReadOnly(True)

        self.analysis_view.setPlaceholderText(
            "Analyze a library to display results."
        )

        self.analysis_view.setStyleSheet(
            "QPlainTextEdit {"
            "background: #24282f;"
            "border: 1px solid #363b43;"
            "padding: 12px;"
            "font-family: monospace;"
            "}"
        )

        layout.addWidget(self.analysis_view, 1)

        return page

    def start_analysis(self):

        if self.worker is None:
            self.clear_audio()
            self.export_page.clear()

        if self.source is None or self.worker is not None:
            return

        self.analysis_result = None
        self.acoustic_button.setEnabled(False)
        self.acoustic_policy.setEnabled(False)
        self.acoustic_summary.setText("Acoustic analysis pending")
        self.analysis_view.clear()
        self.mapping_page.clear()

        self.pages.widget(0).setEnabled(False)

        self.progress.setRange(0, 0)

        self.statusBar().showMessage(
            "Analyzing library..."
        )

        self.navigation.setCurrentRow(1)

        self.worker = Worker(
            analyze_source,
            self.source,
            self.mode.currentIndex(),
            parent=self
        )

        self.worker.completed.connect(
            self.analysis_completed
        )

        self.worker.failed.connect(
            self.analysis_failed
        )

        self.worker.finished.connect(
            self.analysis_finished
        )

        self.worker.start()

    def analysis_completed(self, result):

        self.analysis_result = result

        if result["mode"] == "sfz":
            self.export_page.set_source(result["source"])
            self.mapping_page.set_zones(
                result["report"]["zones"]
            )

        self.analysis_view.setPlainText(
            json.dumps(
                result["report"],
                indent=2,
                ensure_ascii=False
            )
        )

        self.statusBar().showMessage(
            "Analysis completed"
        )

    def analysis_failed(self, error):

        self.analysis_view.setPlainText(error)

        self.statusBar().showMessage(
            "Analysis failed"
        )

    def analysis_finished(self):

        self.progress.setRange(0, 100)

        self.progress.setValue(
            100 if self.analysis_result is not None else 0
        )

        self.pages.widget(0).setEnabled(True)

        worker = self.worker
        self.worker = None
        worker.deleteLater()

        available = (
            self.source is not None
            and self.mode.currentIndex() == 0
            and self.analysis_result is not None
        )

        self.acoustic_button.setEnabled(available)
        self.acoustic_policy.setEnabled(available)

        if available and self.analysis_result["mode"] == "audio":
            self.acoustic_summary.setText(
                "Inventory ready | Acoustic analysis available"
            )

    def start_acoustic(self):

        if self.worker is not None or self.source is None:
            return

        if self.mode.currentIndex() != 0:
            return

        self.clear_audio()

        policy = self.acoustic_policy.currentData()

        self.analysis_result = None
        self.mapping_page.clear()
        self.export_page.clear()

        self.acoustic_button.setEnabled(False)
        self.acoustic_policy.setEnabled(False)
        self.pages.widget(0).setEnabled(False)

        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.acoustic_summary.setText(
            "Analyzing acoustic pitch..."
        )

        self.analysis_view.setPlainText(
            "Acoustic analysis running..."
        )

        self.statusBar().showMessage(
            "Acoustic analysis running..."
        )

        self.worker = Worker(
            analyze_acoustic,
            self.source,
            policy=policy,
            report_progress=True,
            parent=self
        )

        self.worker.progress.connect(
            self.acoustic_progress
        )

        self.worker.completed.connect(
            self.acoustic_completed
        )

        self.worker.failed.connect(
            self.acoustic_failed
        )

        self.worker.finished.connect(
            self.analysis_finished
        )

        self.worker.start()

    def acoustic_progress(self, current, total, filename):

        self.progress.setValue(
            min(99, int(current * 100 / max(1, total)))
        )

        self.acoustic_summary.setText(
            f"Analyzing sample {current}/{total}"
        )

        self.statusBar().showMessage(
            f"{current}/{total} | {filename}"
        )

    def acoustic_completed(self, result):

        pitch = result["report"]["pitch_summary"]
        mapping = result["mapping"]
        summary = mapping["summary"]

        self.acoustic_summary.setText(
            f"Samples: {pitch['analyzed_samples']} | "
            f"Stable: {pitch['stable_candidates']} | "
            f"Notes: {pitch['acoustic_note_count']} | "
            f"Zones: {summary['mapped_zones']} | "
            f"Alternatives: {summary['alternative_samples']} | "
            f"Review: {summary['review_items']}"
        )

        self.analysis_view.setPlainText(
            json.dumps(
                {
                    "pitch_summary": pitch,
                    "mapping": mapping
                },
                indent=2,
                ensure_ascii=False
            )
        )

        if mapping["status"] == "ready_for_preview":

            self.mapping_page.set_zones(mapping["zones"])
            self.audio_page.set_available(True)
            self.tuning_page.set_available(True)
            self.export_page.set_source(
                result["source"], acoustic=True
            )

            self.statusBar().showMessage(
                "Acoustic analysis completed | Mapping ready"
            )

        else:

            self.mapping_page.clear()

            self.statusBar().showMessage(
                "Acoustic analysis completed | Review required"
            )

        self.analysis_result = result

    def acoustic_failed(self, error):

        self.acoustic_summary.setText(
            "Acoustic analysis failed"
        )

        self.analysis_failed(error)

    def mapping_policy_changed(self):

        if self.worker is not None:
            return

        if (
            self.analysis_result is not None
            and self.analysis_result["mode"] == "acoustic"
        ):

            self.analysis_result = None
            self.mapping_page.clear()
            self.export_page.clear()
            self.clear_audio()
            self.analysis_view.clear()

            self.acoustic_summary.setText(
                "Policy changed | Repeat acoustic analysis"
            )

            self.progress.setValue(0)

            self.statusBar().showMessage(
                "Mapping invalidated | Analyze acoustic pitch again"
            )

    def clear_audio(self):

        self.clear_tuning()

        self.export_page.set_sustain_available(False)

        self.audio_result = None
        self.audio_page.clear()

    def start_audio(self):

        if self.worker is not None:
            return

        result = self.analysis_result

        if not result or result["mode"] != "acoustic":
            return

        if result["mapping"]["status"] != "ready_for_preview":
            return

        self.audio_result = None
        self.export_page.set_sustain_available(False)
        self.audio_page.clear_preview()
        self.audio_page.table.setRowCount(0)
        self.audio_page.set_busy(True)
        self.tuning_page.set_busy(True)

        self.audio_page.summary.setText(
            "Analyzing sustain loops..."
        )

        self.pages.widget(0).setEnabled(False)
        self.acoustic_button.setEnabled(False)
        self.acoustic_policy.setEnabled(False)
        self.export_page.set_busy(True)

        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.statusBar().showMessage(
            "Audio analysis running..."
        )

        self.worker = Worker(
            analyze_audio,
            self.source,
            result["mapping"],
            report_progress=True,
            parent=self
        )

        self.worker.progress.connect(
            self.audio_progress
        )

        self.worker.completed.connect(
            self.audio_completed
        )

        self.worker.failed.connect(
            self.audio_failed
        )

        self.worker.finished.connect(
            self.audio_finished
        )

        self.worker.start()

    def audio_progress(self, current, total, filename):

        self.progress.setValue(
            min(99, int(current * 100 / max(1, total)))
        )

        self.audio_page.summary.setText(
            f"Analyzing sample {current}/{total}"
        )

        self.statusBar().showMessage(
            f"{current}/{total} | {filename}"
        )

    def audio_completed(self, result):

        self.audio_result = result
        self.audio_page.set_result(result)

        self.export_page.set_sustain_available(
            result["summary"]["ready_for_sustain"]
        )

        self.statusBar().showMessage(
            "Audio analysis completed"
        )

    def audio_failed(self, error):

        self.audio_result = None

        self.audio_page.summary.setText(
            "Audio analysis failed"
        )

        QMessageBox.warning(
            self,
            "Audio analysis failed",
            error
        )

        self.statusBar().showMessage(
            "Audio analysis failed"
        )

    def audio_finished(self):

        self.progress.setRange(0, 100)

        self.progress.setValue(
            100 if self.audio_result is not None else 0
        )

        self.pages.widget(0).setEnabled(True)
        self.acoustic_button.setEnabled(True)
        self.acoustic_policy.setEnabled(True)
        self.export_page.set_busy(False)
        self.audio_page.set_busy(False)
        self.tuning_page.set_busy(False)

        worker = self.worker
        self.worker = None
        worker.deleteLater()

    def start_export(
        self, source, destination, package,
        sustain=False, tuned=False
    ):

        if self.worker is not None:
            return

        from copy import deepcopy

        if self.analysis_result is None:
            return

        if self.source is None:
            return

        if Path(source).resolve() != self.source.resolve():
            return

        if sustain and (
            self.analysis_result["mode"] != "acoustic"
            or self.audio_result is None
            or not self.audio_result["summary"]["ready_for_sustain"]
        ):
            return

        approved_files = None
        tuning_snapshot = None

        if tuned:

            if (
                self.analysis_result["mode"] != "acoustic"
                or self.tuning_result is None
                or not self.tuning_page.approved_files
            ):
                return

            try:

                approval = prepare_approved_decisions(
                    self.tuning_result,
                    sorted(self.tuning_page.approved_files)
                )

                approved_files = approval["approved_files"]
                tuning_snapshot = deepcopy(self.tuning_result)

            except (ValueError, KeyError, TypeError) as error:

                QMessageBox.warning(
                    self,
                    "Invalid tuning approvals",
                    str(error)
                )

                return

        self.export_result = None

        self.audio_page.set_busy(True)
        self.tuning_page.set_busy(True)
        self.acoustic_button.setEnabled(False)
        self.acoustic_policy.setEnabled(False)
        self.export_page.set_busy(True)
        self.export_page.result.setPlainText(
            "Converting library..."
        )

        self.pages.widget(0).setEnabled(False)
        self.progress.setRange(0, 0)

        self.statusBar().showMessage(
            "Converting library..."
        )

        if (
            self.analysis_result is not None
            and self.analysis_result["mode"] == "acoustic"
        ):

            self.worker = Worker(
                export_acoustic,
                source,
                deepcopy(self.analysis_result["mapping"]),
                destination,
                package,
                audio_result=(
                    deepcopy(self.audio_result)
                    if sustain else None
                ),
                tuning_result=tuning_snapshot,
                approved_files=approved_files,
                parent=self
            )

        else:

            self.worker = Worker(
                export_library,
                source,
                destination,
                package,
                parent=self
            )

        self.worker.completed.connect(
            self.export_completed
        )

        self.worker.failed.connect(
            self.export_failed
        )

        self.worker.finished.connect(
            self.export_finished
        )

        self.worker.start()

    def export_completed(self, result):

        self.export_result = result

        self.export_page.result.setPlainText(
            json.dumps(
                result,
                indent=2,
                ensure_ascii=False
            )
        )

        self.statusBar().showMessage(
            "Conversion completed successfully"
        )

    def export_failed(self, error):

        self.export_page.result.setPlainText(error)

        last_line = error.strip().splitlines()[-1] if error.strip() else ""

        if last_line.startswith("FileExistsError:"):

            QMessageBox.warning(
                self,
                "Destination already exists",
                "The destination already contains files.\\n\\n"
                "Please choose a different destination folder."
            )

            self.statusBar().showMessage(
                "Export stopped | Destination already exists"
            )

        else:

            QMessageBox.warning(
                self,
                "Conversion failed",
                "The library could not be exported.\\n\\n"
                "See the conversion results for technical details."
            )

            self.statusBar().showMessage(
                "Conversion failed"
            )

    def export_finished(self):

        self.progress.setRange(0, 100)

        self.progress.setValue(
            100 if self.export_result is not None else 0
        )

        self.pages.widget(0).setEnabled(True)
        self.export_page.set_busy(False)
        self.audio_page.set_busy(False)
        self.tuning_page.set_busy(False)

        available = (
            self.analysis_result is not None
            and self.analysis_result["mode"] == "acoustic"
        )

        self.acoustic_button.setEnabled(available)
        self.acoustic_policy.setEnabled(available)

        worker = self.worker
        self.worker = None
        worker.deleteLater()

    def tuning_approvals_changed(self, filenames):

        count = 0

        if filenames and self.tuning_result is not None:

            try:
                approval = prepare_approved_decisions(
                    self.tuning_result,
                    filenames
                )

                count = len(approval["approved_files"])

            except (ValueError, KeyError, TypeError):
                count = 0

        self.export_page.set_tuned_available(count)

    def clear_tuning(self):

        self.tuning_result = None
        self.tuning_page.clear()

    def start_tuning(self):

        if self.worker is not None or self.source is None:
            return

        result = self.analysis_result

        if not result or result["mode"] != "acoustic":
            return

        if result["mapping"]["status"] != "ready_for_preview":
            return

        from copy import deepcopy

        self.tuning_result = None
        self.tuning_page.clear_results()
        self.tuning_page.set_busy(True)

        self.tuning_page.summary.setText(
            "Analyzing sample tuning..."
        )

        self.audio_page.set_busy(True)
        self.export_page.set_busy(True)

        self.pages.widget(0).setEnabled(False)
        self.acoustic_button.setEnabled(False)
        self.acoustic_policy.setEnabled(False)

        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.statusBar().showMessage(
            "Tuning analysis running..."
        )

        self.worker = Worker(
            analyze_tuning,
            self.source,
            deepcopy(result["mapping"]),
            report_progress=True,
            parent=self
        )

        self.worker.progress.connect(
            self.tuning_progress
        )

        self.worker.completed.connect(
            self.tuning_completed
        )

        self.worker.failed.connect(
            self.tuning_failed
        )

        self.worker.finished.connect(
            self.tuning_finished
        )

        self.worker.start()

    def tuning_progress(self, current, total, filename):

        self.progress.setValue(
            min(99, int(current * 100 / max(1, total)))
        )

        self.tuning_page.summary.setText(
            f"Analyzing sample {current}/{total}"
        )

        self.statusBar().showMessage(
            f"{current}/{total} | {filename}"
        )

    def tuning_completed(self, result):

        self.tuning_result = result
        self.tuning_page.set_result(result)

        self.statusBar().showMessage(
            "Tuning analysis completed | Advisory only"
        )

    def tuning_failed(self, error):

        self.tuning_result = None
        self.tuning_page.clear_results()

        self.tuning_page.summary.setText(
            "Tuning analysis failed"
        )

        QMessageBox.warning(
            self,
            "Tuning analysis failed",
            error
        )

        self.statusBar().showMessage(
            "Tuning analysis failed"
        )

    def tuning_finished(self):

        self.progress.setRange(0, 100)

        self.progress.setValue(
            100 if self.tuning_result is not None else 0
        )

        worker = self.worker
        self.worker = None
        worker.deleteLater()

        self.pages.widget(0).setEnabled(True)

        self.acoustic_button.setEnabled(True)
        self.acoustic_policy.setEnabled(True)

        self.audio_page.set_busy(False)
        self.export_page.set_busy(False)
        self.tuning_page.set_busy(False)

    def closeEvent(self, event):

        if self.worker is not None:

            QMessageBox.information(
                self,
                "Analysis running",
                "Please wait until analysis finishes."
            )

            event.ignore()
            return

        self.settings.remember_geometry(
            self.saveGeometry()
        )

        self.settings.sync()

        super().closeEvent(event)


def main():

    app = QApplication(sys.argv)

    app.setApplicationName("SZM Library Converter")
    app.setOrganizationName("SZM")
    app.setDesktopFileName("szm-library-converter")
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
