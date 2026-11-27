"""Background tasks for the SZM desktop interface."""

import traceback

from PySide6.QtCore import QThread, Signal


class Worker(QThread):

    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, function, *args, parent=None, **kwargs):

        super().__init__(parent)

        self.function = function
        self.args = args
        self.kwargs = kwargs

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
