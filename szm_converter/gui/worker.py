"""Background tasks for the SZM desktop interface."""

import traceback

from PySide6.QtCore import QThread, Signal


class Worker(QThread):

    completed = Signal(object)
    failed = Signal(str)
    progress = Signal(int, int, str)

    def __init__(self, function, *args, parent=None, report_progress=False, **kwargs):

        super().__init__(parent)

        self.function = function
        self.args = args
        self.kwargs = kwargs

        if report_progress:
            self.kwargs['progress'] = self.emit_progress

    def emit_progress(self, current, total, sample):
        self.progress.emit(current, total, sample['file'])

    def run(self):

        try:

            result = self.function(
                *self.args,
                **self.kwargs
            )

        except Exception:

            self.failed.emit(traceback.format_exc())

        else:

            self.completed.emit(result)
