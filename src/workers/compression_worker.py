import subprocess
from PyQt5 import QtCore
from pyqttoast import ToastPreset

from src.services import compress_pptx

class CompressionWorker(QtCore.QObject):
    progress_signal = QtCore.pyqtSignal(int)
    log_signal = QtCore.pyqtSignal(str, str)
    finished_signal = QtCore.pyqtSignal(bool)
    toast_signal = QtCore.pyqtSignal(str, str, str, int)
        
    def __init__(self, input_path, output_path, quality, tool_manager):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.quality = quality
        self.tool_manager = tool_manager

    def run(self):
        success = compress_pptx(
            self.input_path, self.output_path, self.quality, self.tool_manager,
            log_callback=self.log_signal.emit,
            progress_callback=self.progress_signal.emit,
            toast_callback=self.toast_signal.emit,
        )
        self.finished_signal.emit(success) 