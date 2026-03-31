from operator import is_
from PyQt5 import QtWidgets, QtCore
from pyqttoast import ToastPreset
import qtawesome as qta

from src.utils import bring_window_to_front, play_notif_sound, flash_taskbar_icon, get_parent_window

class DropZone(QtWidgets.QFrame):
    file_dropped = QtCore.pyqtSignal(str)

    def __init__(self, show_toast=None, parent=None):
        super().__init__(parent)

        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(180)
        self.show_toast = show_toast

        dz_lay = QtWidgets.QVBoxLayout(self)
        dz_lay.setContentsMargins(24, 24, 24, 24)
        dz_lay.setSpacing(8)
        
        self.dz_icon = QtWidgets.QLabel()
        self.dz_icon.setObjectName("DropzoneIcon")
        self.dz_icon.setStyleSheet("""
            QLabel#DropzoneIcon {
                padding: 10px 5px;
            }
        """)
        self.dz_icon.setAlignment(QtCore.Qt.AlignCenter)
        self.dz_icon.setPixmap(qta.icon("msc.files", color="black").pixmap(32,32))

        dz_lbl = QtWidgets.QLabel("Drag & drop PPTX files here, or click Choose files")
        dz_lbl.setAlignment(QtCore.Qt.AlignCenter)
        dz_btn = QtWidgets.QPushButton("Choose files")
        dz_btn.setProperty("role", "ghost")
        dz_btn.setFixedWidth(160)
        dz_btn.setCursor(QtCore.Qt.PointingHandCursor)
        dz_btn.clicked.connect(self.showFileDialog)

        dz_lay.addStretch(1)
        dz_lay.addWidget(self.dz_icon)
        dz_lay.addWidget(dz_lbl)
        dz_lay.addWidget(dz_btn, 0, QtCore.Qt.AlignHCenter)
        dz_lay.addStretch(1)

        self.dz_light_dash_color = "#d1d5db"
        self.dz_light_back_color = "#f8fafc"

        self.dz_dark_dash_color = "#374151"
        self.dz_dark_back_color = "#1f2937"

        self.dz_dash_invalid_color = "#ef4444"
        self.dz_dash_valid_color = "#05C905"

        self._set_dropzone_style(self.dz_light_dash_color, self.dz_light_back_color)

        # State tracking
        self._drag_valid = False
        self._is_dark = False

    def updateDropzoneTheme(self, is_dark: bool):
        self._is_dark = is_dark

        if is_dark:
            self._set_dropzone_style(self.dz_dark_dash_color, self.dz_dark_back_color)
        else:
            self._set_dropzone_style(self.dz_light_dash_color, self.dz_light_back_color)

        self.dz_icon.setPixmap(qta.icon("msc.files", color="black" if not is_dark else "white").pixmap(32,32))

    def _set_dropzone_style(self, dz_dash_color, dz_back_color):
        self.dropzone_stylesheet = "QFrame#DropZone { border: 2px dashed " + dz_dash_color + "; background: " + dz_back_color + "; border-radius: 16px; } "
        self.setStyleSheet(self.dropzone_stylesheet)

    def _reset_to_default(self):
        if self._is_dark:
            self._set_dropzone_style(self.dz_dark_dash_color, self.dz_dark_back_color)
        else:
            self._set_dropzone_style(self.dz_light_dash_color, self.dz_light_back_color)
        
        self._drag_valid = False

    def showFileDialog(self):
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select PPTX file", "", "PowerPoint Files (*.pptx)"
        )
        if file_path:
            self._reset_to_default()
            self.file_dropped.emit(file_path)

    def dragEnterEvent(self, event):
        hasInvalidFile = False
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                for url in urls:
                    file_path = url.toLocalFile().lower()
                    if file_path.endswith(".pptx"):
                        self._set_dropzone_style(self.dz_dash_valid_color, self.dz_light_back_color if not self._is_dark else self.dz_dark_back_color)
                        self._drag_valid = True
                        event.acceptProposedAction()
                        continue
                    else:
                        self._set_dropzone_style(self.dz_dash_invalid_color, self.dz_light_back_color if not self._is_dark else self.dz_dark_back_color)
                        self._drag_valid = False
                        hasInvalidFile = True
                        event.accept()
                        return

        if hasInvalidFile:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dragLeaveEvent(self, event):
        self._reset_to_default()
        event.accept()

    def dropEvent(self, event):
        self._reset_to_default()
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                file_path = url.toLocalFile()
                if file_path.lower().endswith(".pptx"):
                    self.file_dropped.emit(file_path)
                else:
                    if self.show_toast:
                        self.show_toast("Incorrect File", "Only PPTX files are allowed to be dropped!", 'error', 5000)
                    play_notif_sound("error")
                    flash_taskbar_icon(get_parent_window(self))
                    bring_window_to_front(get_parent_window(self))
        event.acceptProposedAction()
