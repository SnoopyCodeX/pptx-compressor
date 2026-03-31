from typing import Dict, Iterable, Literal
from PyQt5 import QtWidgets, QtCore, QtGui
import qtawesome as qta

from src.ui.components.marquee_label import MarqueeLabel

type FileListItemStatus = Literal['added', 'waiting', 'in-progress', 'done', 'failed', 'stopped']

class FileQueue(QtWidgets.QWidget):
    item_removed_from_queue = QtCore.pyqtSignal(int)
    item_open_file_location = QtCore.pyqtSignal(int)

    def __init__(self, files=None, parent=None):
        super().__init__(parent)

        self._is_dark = False
        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        # Empty state
        self.empty_widget = QtWidgets.QWidget()
        empty_layout = QtWidgets.QVBoxLayout(self.empty_widget)
        empty_layout.setAlignment(QtCore.Qt.AlignCenter)

        self.empty_icon = QtWidgets.QLabel()
        self.empty_icon.setPixmap(qta.icon("msc.server-process").pixmap(48, 48))
        self.empty_text = QtWidgets.QLabel("There are no files to compress in the queue")
        empty_text_font = self.empty_text.font(); empty_text_font.setPixelSize(14)
        self.empty_text.setFont(empty_text_font)
        self.empty_text.setStyleSheet("color: gray;")
        self.empty_text.setAlignment(QtCore.Qt.AlignCenter)
        self.empty_text.setWordWrap(True)

        empty_layout.addWidget(self.empty_icon, 0, QtCore.Qt.AlignHCenter)
        empty_layout.addWidget(self.empty_text, 0, QtCore.Qt.AlignHCenter)

        # File list
        self.list_widget = QtWidgets.QListWidget()
        self.list_widget.setStyleSheet("padding: 0px; margin: 0px;")
        self.list_widget.setSpacing(12)
        self.list_widget.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.list_widget.setFocusPolicy(QtCore.Qt.NoFocus)
        self.list_widget.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self.list_widget.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.list_widget.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.list_widget.setSizeAdjustPolicy(QtWidgets.QAbstractScrollArea.AdjustToContents)
        self.list_widget.setResizeMode(QtWidgets.QListView.Adjust)
        self.list_widget.setUniformItemSizes(False)
        self.list_widget.setItemAlignment(QtCore.Qt.AlignLeft)

        # Add both to stacked layout
        self.stacked = QtWidgets.QStackedLayout()
        self.stacked.addWidget(self.empty_widget)  # index 0
        self.stacked.addWidget(self.list_widget)   # index 1
        self.layout.addLayout(self.stacked)

        # Initialize with files
        self.items: Iterable[FileListItem] = []
        self.set_files(files or [])

    def updateColorsBasedOnTheme(self, is_dark: bool):
        self._is_dark = is_dark
        self.empty_icon.setPixmap(qta.icon("msc.server-process", color='#979797' if is_dark else 'gray').pixmap(48, 48))
        self.empty_text.setStyleSheet("color: gray;" if not is_dark else "color: #979797;")
        self._updateListItemColorsBasedOnTheme(is_dark)

    def _updateListItemColorsBasedOnTheme(self, is_dark: bool):
        for i, _ in enumerate(self.items):
            item = self.items[i]
            item.widget.updateColorsBasedOnTheme(is_dark)

    def set_files(self, files):
        """Update file list with given files."""
        self.items.clear()
        self.list_widget.clear()
        if not files:
            self.stacked.setCurrentIndex(0)  # show empty
            return

        self.stacked.setCurrentIndex(1)  # show list
        for idx, file in enumerate(files, start=1):
            item = FileListItem(idx, file["name"], file["size"], file.get("status", 'added'))

            item.widget.open_file_location_button_clicked.connect(lambda i=idx: self._on_open_file_location_clicked(i-1))
            item.widget.remove_from_queue_action_button_clicked.connect(lambda i=idx: self._on_remove_from_queue_button_clicked(i-1))
            item.widget.updateColorsBasedOnTheme(self._is_dark)

            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, item.widget)
            self.items.append(item)

        QtCore.QTimer.singleShot(0, self._update_item_widths)

    def clear_files(self):
        """Clears the entire the list"""
        self.items.clear()
        self.list_widget.clear()
        self.stacked.setCurrentIndex(0)
        QtCore.QTimer.singleShot(0, self._update_item_widths)

    def add_file(self, file: tuple|dict):
        self.stacked.setCurrentIndex(1)

        index = len(self.items)

        item = FileListItem(index + 1, file['name'], file['size'], file.get('status', 'added'))
        item.widget.open_file_location_button_clicked.connect(lambda i=index: self._on_open_file_location_clicked(i))
        item.widget.remove_from_queue_action_button_clicked.connect(lambda i=index: self._on_remove_from_queue_button_clicked(i))
        item.widget.updateColorsBasedOnTheme(self._is_dark)

        self.list_widget.addItem(item)
        self.list_widget.setItemWidget(item, item.widget)
        self.items.append(item)

        QtCore.QTimer.singleShot(0, self._update_item_widths)

    def update_progress(self, index, value):
        """Update the progress of the file at a given index (0-based)."""
        if 0 <= index < len(self.items):
            self.items[index].widget.update_progress(value)
    
    def update_status(self, index, status: FileListItemStatus):
        if 0 <= index < len(self.items):
            self.items[index].widget.update_status(status)

        self._update_item_widths()

    def update_status_new_size_label(self, index, status_new_size_label: str):
        if 0 <= index < len(self.items):
            self.items[index].widget.update_status_new_size_label(status_new_size_label)
            
        self._update_item_widths()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_item_widths()

    def _update_item_widths(self):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            widget = self.list_widget.itemWidget(item)
            if widget:
                item.setSizeHint(QtCore.QSize(
                    self.list_widget.viewport().width(), 
                    widget.sizeHint().height()
                ))

    def _on_remove_from_queue_button_clicked(self, index: int):
        if 0 <= index < len(self.items):
            # Remove the widget + item
            item = self.items.pop(index)
            row = self.list_widget.row(item)
            self.list_widget.takeItem(row)

            # Re-sync indices for all items after removal
            for new_index, file_item in enumerate(self.items, start=1):
                file_item.widget.update_index(new_index)

            # Re-bind callbacks with updated indices
            for new_index, file_item in enumerate(self.items):
                file_item.widget.remove_from_queue_action_button_clicked.disconnect()
                file_item.widget.open_file_location_button_clicked.disconnect()

                file_item.widget.remove_from_queue_action_button_clicked.connect(lambda i=new_index: self._on_remove_from_queue_button_clicked(i))
                file_item.widget.open_file_location_button_clicked.connect(lambda i=new_index: self._on_open_file_location_clicked(i))

            # Show empty state if no files left
            if not self.items:
                self.stacked.setCurrentIndex(0)

            # Emit item removed event
            self.item_removed_from_queue.emit(index)

        # Update item widths
        QtCore.QTimer.singleShot(0, self._update_item_widths)

    def _on_open_file_location_clicked(self, index: int):
        # Emit open file location event
        self.item_open_file_location.emit(index)

class FileListItem(QtWidgets.QListWidgetItem):
    """Custom QListWidgetItem that holds a FileItem card."""
    def __init__(self, index, name, size, status: FileListItemStatus, parent=None):
        super().__init__(parent=parent)
        self.widget = FileItem(index, name, size, status, parent)
        self.setSizeHint(self.widget.sizeHint())
        self.setFlags(QtCore.Qt.ItemFlag.NoItemFlags)
        
class FileItem(QtWidgets.QFrame):
    remove_from_queue_action_button_clicked = QtCore.pyqtSignal()
    open_file_location_button_clicked = QtCore.pyqtSignal()

    """The card-like widget shown inside each list item."""
    def __init__(self, index, name, size, status: FileListItemStatus, parent=None):
        super().__init__(parent)

        self.status_labels: Dict[str, str] = {
            'waiting': 'Pending...',
            'in-progress': 'Compressing...',
            'done': 'Compressed',
            'failed': 'Failed to compress'
        }

        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(4, 8, 12, 8)
        main_layout.setSpacing(6)
        main_layout.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)

        # ---- Top row ----
        row = QtWidgets.QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        num_icon = QtWidgets.QLabel(str(index))
        num_icon.setFixedSize(28, 28)
        num_icon.setAlignment(QtCore.Qt.AlignCenter)
        num_icon.setStyleSheet("""
            QLabel {
                background: #f97316;
                color: white;
                font-weight: bold;
                border-radius: 14px;
            }
        """)

        # File info
        info_layout = QtWidgets.QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)

        file_label = MarqueeLabel(name)
        file_label.setStyleSheet("font-weight: 500;")

        self.size_label = QtWidgets.QLabel(size)
        size_label_font = self.size_label.font(); size_label_font.setPixelSize(11)
        self.size_label.setFont(size_label_font)
        self.size_label.setStyleSheet("color: gray;")

        info_layout.addWidget(file_label)
        info_layout.addWidget(self.size_label)

        # Status label layout
        self.status_layout = QtWidgets.QVBoxLayout()
        self.status_layout.setContentsMargins(0, 0, 0, 0)
        self.status_layout.setSpacing(4)
        self.status_layout.setAlignment(QtCore.Qt.AlignBottom)

        # New size label (eg: "2.1 MB (37%)")
        self.status_new_size_label = QtWidgets.QLabel('2.1 MB (37%)')
        self.status_new_size_label.setStyleSheet("color: #16a34a; font-weight: bold; font-size: 12px;")
        self.status_new_size_label.setVisible(status in ['done'])
        self.status_layout.addWidget(self.status_new_size_label)

        # Layout for the action buttons
        self.action_button_layout = QtWidgets.QHBoxLayout()
        self.action_button_layout.setContentsMargins(0, 0, 0, 0)
        self.action_button_layout.setSpacing(2)
        self.action_button_layout.setAlignment(QtCore.Qt.AlignVCenter | QtCore.Qt.AlignRight)
        self.status_layout.addLayout(self.action_button_layout)

        # Remove from queue action button
        self.remove_from_queue_action_button = QtWidgets.QToolButton()
        self.remove_from_queue_action_button.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.remove_from_queue_action_button.setToolTip("Remove from queue")
        self.remove_from_queue_action_button.setIcon(qta.icon("msc.trash"))
        self.remove_from_queue_action_button.setIconSize(QtCore.QSize(18, 18))
        self.remove_from_queue_action_button.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.remove_from_queue_action_button.setVisible(status in ['waiting', 'stopped', 'failed', 'added'])
        self.remove_from_queue_action_button.clicked.connect(self.remove_from_queue_action_button_clicked.emit)
        self.action_button_layout.addWidget(self.remove_from_queue_action_button)

        # Status label
        self.status_label = QtWidgets.QLabel(self.status_labels[status] if status != 'added' else '')
        status_label_font = self.status_label.font(); status_label_font.setPixelSize(12)
        self.status_label.setFont(status_label_font)
        self.status_label.setVisible(status != 'added')
        self.status_label.setStyleSheet("color: #757270;")
        self.status_label.setAlignment(QtCore.Qt.AlignRight)
        self.status_layout.addSpacing(4)
        self.status_layout.addWidget(self.status_label)

        row.addWidget(num_icon)
        row.addLayout(info_layout)
        row.addLayout(self.status_layout)

        # Open file location action button
        self.open_file_location_button = QtWidgets.QToolButton()
        self.open_file_location_button.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.open_file_location_button.setToolTip("Open file location")
        self.open_file_location_button.setIcon(qta.icon("msc.file-symlink-directory"))
        self.open_file_location_button.setIconSize(QtCore.QSize(18, 18))
        self.open_file_location_button.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.open_file_location_button.setVisible(status in ['done'])
        self.open_file_location_button.clicked.connect(self.open_file_location_button_clicked.emit)
        row.addWidget(self.open_file_location_button)

        # ---- Progress bar ----
        self.progress = QtWidgets.QProgressBar()
        self.progress.setFixedHeight(4)

        if status == 'in-progress':
            self.progress.setRange(0, 100)
            self.progress.setVisible(True)
        elif status == 'waiting':
            self.progress.setRange(0, 0)
            self.progress.setVisible(True)
        elif status in ['done', 'failed', 'added']:
            self.progress.setVisible(False)

        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("""
            QProgressBar {
                border: none;
                background: #f0f0f0;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background-color: #f97316;
                border-radius: 2px;
            }
        """)

        main_layout.addLayout(row, 1)
        main_layout.addWidget(self.progress)

    def updateColorsBasedOnTheme(self, is_dark: bool):
        self.remove_from_queue_action_button.setIcon(qta.icon("msc.trash", color='white' if is_dark else 'black'))
        self.open_file_location_button.setIcon(qta.icon('msc.file-symlink-directory', color='white' if is_dark else 'black'))
        self.status_label.setStyleSheet(f"color: {'#757270' if not is_dark else "#BDBCBB"};")
        self.size_label.setStyleSheet(f"color: {'gray' if not is_dark else '#BDBCBB'};")

    def update_progress(self, value):
        """Update progress bar"""
        self.progress.setValue(value)
        self.status_label.setText(f"Compressing {value}%...")

    def update_index(self, index: int):
        """Update the visible index number for this file item."""
        self.findChild(QtWidgets.QLabel).setText(str(index))

    def update_status(self, status: FileListItemStatus):
        if status in ['waiting', 'in-progress', 'done', 'failed']:
            self.status_label.setText(self.status_labels[status])
            self.status_label.setVisible(True)
        else:
            self.status_label.setVisible(False)

        if status == 'in-progress':
            self.progress.setRange(0, 100)
            self.progress.setVisible(True)
            self.status_new_size_label.setVisible(False)
            self.remove_from_queue_action_button.setVisible(False)
            self.open_file_location_button.setVisible(False)
        elif status in ['waiting', 'added']:
            self.progress.setRange(0, 0) # Indeterminate progress bar
            self.progress.setVisible(status == 'waiting')
            self.status_new_size_label.setVisible(False)
            self.remove_from_queue_action_button.setVisible(True)
            self.open_file_location_button.setVisible(False)
        elif status in ['done', 'failed']:
            self.progress.setVisible(False)
            self.status_new_size_label.setVisible(status == 'done')
            self.remove_from_queue_action_button.setVisible(status in ['failed'])
            self.open_file_location_button.setVisible(status not in ['failed'])

    def update_status_new_size_label(self, status_new_size_label: str):
        self.status_new_size_label.setVisible(True)
        self.status_new_size_label.setText(status_new_size_label)