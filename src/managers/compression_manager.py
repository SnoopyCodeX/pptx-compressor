import os
from datetime import datetime
from PyQt5 import QtCore

from src.managers.tool_manager import ToolManager
from src.workers import CompressionWorker

class CompressionManager(QtCore.QObject):
    compression_started = QtCore.pyqtSignal(int)
    compression_finished = QtCore.pyqtSignal(int, bool, str)
    compression_progress = QtCore.pyqtSignal(int, int)
    compression_toast = QtCore.pyqtSignal(str, str, str, int)
    compression_log = QtCore.pyqtSignal(str, str)

    def __init__(self, tool_manager: ToolManager, parent=None):
        super().__init__(parent=parent)
        self.tool_manager = tool_manager
        self.tasks: list[dict] = []
        self.current_worker: CompressionWorker | None = None
        self.current_thread: QtCore.QThread | None = None
        self.running: bool = False
        self.finished: bool = False
        self.output_path: str | None = None
        self.quality: str | None = None

    def start(self, output_path, quality):
        if self.running:
            return

        self.running = True
        self.finished = False
        self.output_path = output_path
        self.quality = quality
        self._start_next()

    def addTask(self, input_path):
        self.tasks.append({
            'path': input_path,
            'done': False
        })
        
        if self.running and not self.current_worker:
            self._start_next()

    def removeTask(self, index):
        if 0 <= index < len(self.tasks):
            self.tasks.pop(index)

    def stop(self):
        self.running = False
        self.finished = False

        # Check if there is a running thread, kill if there is
        if self.current_thread and self.current_worker:
            self.current_thread.quit()

    def _start_next(self):
        if not self.running or not self.tasks:
            return

        # Find tasks to do
        for idx, task in enumerate(self.tasks):
            if not task['done']:
                self._run_task(idx, task['path'])
                return

        # No more tasks to do
        self.finished = True

    def _run_task(self, index: int, input_path: str):
        timestamp = datetime.strftime(datetime.now(), "%Y%m%d_%H%M%S")
        output_path = os.path.join(
            self.output_path, 
            os.path.basename(input_path.rstrip(".pptx") + f"_{timestamp}_compressed_{self.quality}.pptx")
        )

        worker = CompressionWorker(input_path, output_path, self.quality, self.tool_manager)
        thread = QtCore.QThread(self)
        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        worker.log_signal.connect(self.compression_log.emit)
        worker.toast_signal.connect(self.compression_finished.emit)
        worker.progress_signal.connect(lambda percent, idx=index: self.compression_progress.emit(idx, percent))
        worker.finished_signal.connect(lambda success, idx=index, out_path=output_path: self._on_task_finished(idx, success, out_path if success else ""))
        worker.finished_signal.connect(lambda *_: thread.quit())
        worker.finished_signal.connect(lambda *_: thread.wait())

        self.current_worker = worker
        self.current_thread = thread
        self.compression_started.emit(index)

        thread.finished.connect(self._cleanup_current)
        thread.start()

    def _on_task_finished(self, index: int, success: bool, out_path: str|None):
        self.tasks[index]['done'] = True
        self.compression_finished.emit(index, success, out_path)
        self._start_next()

    def _cleanup_current(self):
        self.current_worker = None
        self.current_thread = None
