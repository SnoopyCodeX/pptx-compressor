from datetime import datetime
from typing import Literal
from PyQt5 import QtWidgets, QtCore, QtGui
import qtawesome as qta

from src.ui.components.dropzone import DropZone
from src.ui.components.file_queue import FileQueue

class HomePage(QtWidgets.QWidget):
    file_dropped = QtCore.pyqtSignal(str)
    start_compression = QtCore.pyqtSignal()
    start_another_compression = QtCore.pyqtSignal()
    file_removed_from_queue = QtCore.pyqtSignal(int)
    open_file_location_clicked = QtCore.pyqtSignal(int)
    compression_quality_changed = QtCore.pyqtSignal(int)

    def __init__(self, show_toast=None, parent=None):
        super().__init__(parent)
        self.show_toast = show_toast
        self._init_ui()

    def _init_ui(self):
        """Initialize UI for HomePage"""
        root = QtWidgets.QHBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(16)

        # ---------- Left container (Dropzone above, Log 70%) ----------
        left = QtWidgets.QFrame()
        left.setMinimumWidth(420)
        left_lay = QtWidgets.QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(12)

        self.dropzone = DropZone(show_toast=self.show_toast)
        self.dropzone.file_dropped.connect(self.file_dropped.emit)
        left_lay.addWidget(self.dropzone, 3)  # 30%

        log_label = QtWidgets.QLabel("Compression Log")
        left_lay.addWidget(log_label)
        self.log_container = QtWidgets.QTextEdit()
        self.log_container.setObjectName("LogContainer")
        self.log_container.setReadOnly(True)
        self.log_container.setMinimumHeight(200)
        left_lay.addWidget(self.log_container, 7)       # 70%

        # ---------- Right container ----------
        right = QtWidgets.QFrame()
        right_lay = QtWidgets.QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(12)

        # Header
        title = QtWidgets.QLabel("PowerPoint Compression Results")
        title_font = title.font(); title_font.setPointSize(15); title_font.setBold(True)
        title.setFont(title_font)
        right_lay.addWidget(title, alignment=QtCore.Qt.AlignHCenter|QtCore.Qt.AlignVCenter)

        stats_row = QtWidgets.QHBoxLayout()
        self.orig_lbl = QtWidgets.QLabel("<span style='font-weight: bold;'>Original Size:</span> 0 MB")
        self.new_lbl  = QtWidgets.QLabel("<span style='font-weight: bold;'>New Size:</span> 0 MB")
        orig_lbl_font = self.orig_lbl.font(); orig_lbl_font.setPointSize(11); self.orig_lbl.setFont(orig_lbl_font)
        new_lbl_font = self.new_lbl.font(); new_lbl_font.setPointSize(11); self.new_lbl.setFont(new_lbl_font)
        stats_row.addWidget(self.orig_lbl)
        stats_row.addStretch(1)
        stats_row.addWidget(self.new_lbl)
        right_lay.addLayout(stats_row)

        self.files_processed_label = QtWidgets.QLabel("0 files processed")
        self.files_processed_label.setObjectName("FilesProcessedLabel")
        right_lay.addWidget(self.files_processed_label)

        # Success-like card (% saved)
        self.total_saved_percent_card = QtWidgets.QFrame()
        self.total_saved_percent_card.setObjectName("StatCard")
        self.total_saved_percent_card.setVisible(False)
        card_lay = QtWidgets.QHBoxLayout(self.total_saved_percent_card)
        card_lay.setContentsMargins(12, 10, 12, 10)
        self.card_icon = QtWidgets.QLabel()
        self.card_icon.setFixedWidth(22)
        self.card_icon.setPixmap(qta.icon("msc.pass", color="green").pixmap(16,16))
        self.saved_lbl = QtWidgets.QLabel("45% file size saved")
        card_lay.addWidget(self.card_icon)
        card_lay.addWidget(self.saved_lbl)
        right_lay.addWidget(self.total_saved_percent_card)
        right_lay.addSpacing(2)

        self.file_queue_list = FileQueue()
        self.file_queue_list.setMinimumHeight(260)
        self.file_queue_list.item_removed_from_queue.connect(self.file_removed_from_queue.emit)
        self.file_queue_list.item_open_file_location.connect(self.open_file_location_clicked.emit)
        right_lay.addWidget(self.file_queue_list, 1)

        # Compression quality layout
        compression_quality_layout = QtWidgets.QVBoxLayout()
        compression_quality_label = QtWidgets.QLabel()
        compression_quality_label.setText('Choose compression quality:')
        compression_quality_layout.addWidget(compression_quality_label)
        self.compression_quality_dropdown = QtWidgets.QComboBox()
        self.compression_quality_dropdown.addItems([
            'Highest (Smallest file size, slowest)', 
            'Medium (Medium file size, slow)', 
            'Low (Lowest compression, fast)'
        ])
        self.compression_quality_dropdown.currentIndexChanged.connect(self.compression_quality_changed.emit)
        compression_quality_layout.addWidget(self.compression_quality_dropdown, 1)
        compression_quality_layout.addStretch(1)
        
        bottom_actions_layout = QtWidgets.QHBoxLayout()
        self.compress_btn = QtWidgets.QPushButton("Compress")
        self.compress_btn.setIcon(qta.icon("msc.layers", color="white"))
        self.compress_btn.setIconSize(QtCore.QSize(18, 18))
        self.compress_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.compress_btn.clicked.connect(self.start_compression.emit)

        self.another_btn = QtWidgets.QPushButton("Compress Another")
        self.another_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.another_btn.clicked.connect(self.start_another_compression.emit)
        self.another_btn.setVisible(False)

        bottom_actions_layout.addWidget(self.compress_btn)
        bottom_actions_layout.addWidget(self.another_btn)
        compression_quality_layout.addLayout(bottom_actions_layout)
        right_lay.addLayout(compression_quality_layout)

        # split left and right by 70-30
        root.addWidget(left, 7)
        root.addWidget(right, 3)

    def updateColorsBasedOnTheme(self, is_dark: bool):
        self.dropzone.updateDropzoneTheme(is_dark)
        self.file_queue_list.updateColorsBasedOnTheme(is_dark)
        self.saved_lbl.setStyleSheet(f"color: {'white' if is_dark else '#16a34a'};")
        self.card_icon.setPixmap(qta.icon("msc.pass", color=("#16a34a" if not is_dark else "white")).pixmap(16,16))

    def log(self, msg, level: Literal["info", "success", "error", "warn", "debug", "trace", "verbose"]="info"):
        levels = {
            "info":    ("INFO     ", "#60a5fa"),   # blue
            "success": ("SUCCESS  ", "#22c55e"),   # green
            "error":   ("ERROR    ", "#ef4444"),   # red
            "warn":    ("WARN     ", "#f59e0b"),   # yellow
            "debug":   ("DEBUG    ", "#9ca3af"),   # gray
            "trace":   ("TRACE    ", "#8b5cf6"),   # purple
            "verbose": ("VERBOSE  ", "#10b981"),   # teal
        }

        label, color = levels.get(level, ("INFO   ", "#60a5fa"))

        # Timestamp in HH:MM:SS
        timestamp = datetime.now().strftime("%H:%M:%S")

        # Append formatted log
        self.log_container.append(
            f'<pre style="margin:0;">'
            f'<span style="color:#9ca3af;">{timestamp}</span> '
            f'<span style="color:{color};">{label}</span> '
            f'{msg}'
            f'</pre>'
        )

        self.log_container.moveCursor(QtGui.QTextCursor.End)
        self.log_container.ensureCursorVisible()

    def clear_log(self):
        self.log_container.clear()