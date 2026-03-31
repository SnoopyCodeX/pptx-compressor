from PyQt5 import QtWidgets, QtCore, QtGui
import qtawesome as qta 

class TitleBar(QtWidgets.QWidget):
    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self._parent = parent
        self.setFixedHeight(42)
        self.setObjectName("TitleBar")
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(8)

        self.icon_label = QtWidgets.QLabel()
        self.icon_label.setFixedSize(20, 20)
        self.icon_label.setPixmap(qta.icon('fa5s.compress', color="#eb520c").pixmap(18, 18))
        layout.addWidget(self.icon_label)

        self.title_label = QtWidgets.QLabel(title)
        self.title_label.setStyleSheet("font-weight:600; letter-spacing:0.3px;")
        layout.addWidget(self.title_label, 1)

        self.min_btn = QtWidgets.QPushButton()
        self.max_btn = QtWidgets.QPushButton()
        self.close_btn = QtWidgets.QPushButton()
        for b in (self.min_btn, self.max_btn, self.close_btn):
            b.setFixedSize(36, 28)
            b.setCursor(QtCore.Qt.PointingHandCursor)
            b.setFlat(True)

        # Initialize icons using a thinner/regular style where available
        self._base_icon_color = "#374151"           # Neutral gray
        self._hover_icon_color = "#111827"          # Darker on hover
        self._close_hover_icon_color = "#ffffff"    # White for close icon
        self._icon_size = 14

        self.min_btn.clicked.connect(self._on_min)
        self.max_btn.clicked.connect(self._on_max)
        self.close_btn.clicked.connect(self._on_close)
        self.close_btn.setObjectName("CloseButton")

        layout.addWidget(self.min_btn)
        layout.addWidget(self.max_btn)
        layout.addWidget(self.close_btn)

        self._drag_pos = None

        # Hover icon color changes
        for b in (self.min_btn, self.max_btn, self.close_btn):
            b.installEventFilter(self)

        self.close_effect = QtWidgets.QGraphicsColorizeEffect()
        self.close_effect.setColor(QtGui.QColor("#ef4444"))
        self.close_effect.setStrength(0)  # start transparent
        self.close_btn.setGraphicsEffect(self.close_effect)

        self._apply_icons()

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self._drag_pos = event.globalPos() - self._parent.frameGeometry().topLeft()
            self._click_rel = event.pos()  # store relative pos inside window
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & QtCore.Qt.LeftButton:
            if self._parent.isMaximized():
                # Restore from maximized on drag
                old_width = self._parent.width()
                self._parent.showNormal()
                self._apply_icons()

                # Keep cursor anchored proportionally
                ratio = self._click_rel.x() / old_width
                new_x = int(self._parent.width() * ratio)
                self._drag_pos = QtCore.QPoint(new_x, self._click_rel.y())

            # Move window with cursor
            self._parent.move(event.globalPos() - self._drag_pos)

            # --- Snap-back behavior ---
            screen_geo = QtWidgets.QApplication.primaryScreen().availableGeometry()
            if event.globalPos().y() <= screen_geo.top() + 5:  # near the top
                self._parent.showMaximized()
                self._drag_pos = None  # stop dragging after maximize
                self._apply_icons()
            event.accept()

    def updateColorsBasedOnTheme(self, is_dark: bool):
        if is_dark:
            self._base_icon_color = "#d1d5db"          
            self._hover_icon_color = "#f9fafb"         
            self._close_hover_icon_color = "#fca5a5"   
        else:
            self._base_icon_color = "#374151"          
            self._hover_icon_color = "#111827"         
            self._close_hover_icon_color = "#ffffff"

        self._apply_icons()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def _on_min(self):
        self._parent.showMinimized()

    def _on_max(self):
        if self._parent.isMaximized():
            self._parent.showNormal()
        else:
            self._parent.showMaximized()

    def _on_close(self):
        self._parent.close()

    def _apply_icons(self, hovered_button=None):
        if qta:
            def make_icon(name, hovered=False, is_close=False):
                color = self._hover_icon_color if hovered else self._base_icon_color
                if is_close and hovered:
                    color = self._close_hover_icon_color
                try:
                    return qta.icon(f'msc.{name}', color=color)
                except Exception as e:
                    print(f"Icon load error (msc.{name}): {e}")
                    
                return None

            self.min_btn.setIcon(make_icon('chrome-minimize', hovered=(hovered_button is self.min_btn)))
            max_name = 'chrome-restore' if self._parent.isMaximized() else 'chrome-maximize'
            self.max_btn.setIcon(make_icon(max_name, hovered=(hovered_button is self.max_btn)))
            self.close_btn.setIcon(make_icon('chrome-close', hovered=(hovered_button is self.close_btn), is_close=True))

            for b in (self.min_btn, self.max_btn, self.close_btn):
                b.setIconSize(QtCore.QSize(self._icon_size, self._icon_size))
        else:
            self.min_btn.setText('—')
            self.max_btn.setText('▢' if not self._parent.isMaximized() else '❐')
            self.close_btn.setText('✕')

    def eventFilter(self, obj, event):
        if obj in (self.min_btn, self.max_btn, self.close_btn):
            if event.type() == QtCore.QEvent.Enter:
                self._apply_icons(hovered_button=obj)
            elif event.type() == QtCore.QEvent.Leave:
                self._apply_icons(hovered_button=None)
            elif event.type() in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonRelease):
                # Refresh icons on press/release to keep colors consistent
                self._apply_icons(hovered_button=obj if event.type() == QtCore.QEvent.MouseButtonPress else None)
        return super().eventFilter(obj, event)