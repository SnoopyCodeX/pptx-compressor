from typing import Dict
from PyQt5 import QtCore, QtWidgets
import qtawesome as qta

class SidebarMenu(QtWidgets.QFrame):
    pageRequested = QtCore.pyqtSignal(int)
    themeToggled = QtCore.pyqtSignal(bool)

    def __init__(self, settings, parent=None, labels: Dict[str, str] = None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setMinimumWidth(64)
        self.setMaximumWidth(64)
        self.setFixedWidth(64)
        self.setAttribute(QtCore.Qt.WA_StyledBackground, True)
        self._settings = settings
        self._is_dark_mode = settings.get('theme', 'light').lower() == 'dark'

        self._button_group = QtWidgets.QButtonGroup(self)
        self._button_group.setExclusive(True)

        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(8, 12, 8, 12)
        lay.addSpacing(8)

        def make_btn(text, icon_name, index):
            btn = QtWidgets.QToolButton()
            btn.setCheckable(True)
            btn.setProperty("sidebar", True)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.setToolButtonStyle(QtCore.Qt.ToolButtonIconOnly)
            btn.setIcon(qta.icon(icon_name))
            btn.setIconSize(QtCore.QSize(20, 20))
            btn.setToolTip(text)
            btn.setProperty("icon_name", icon_name)
            self._button_group.addButton(btn, index)
            return btn

        # add buttons
        if labels is not None:
            if not isinstance(labels, dict):
                raise ValueError("labels must be a dictionary of {label: icon_name}")
            if len(labels) < 1:
                raise ValueError("labels must contain at least one item")

            for idx, (label, icon) in enumerate(labels.items()):
                btn = make_btn(label, icon, idx)
                btn.setChecked(idx == 0)
                lay.addWidget(btn)

        lay.addStretch(1)

        # Theme toggle button
        self.theme_toggle = QtWidgets.QToolButton()
        self.theme_toggle.setProperty("sidebar", True)
        self.theme_toggle.setCursor(QtCore.Qt.PointingHandCursor)
        self.theme_toggle.setToolButtonStyle(QtCore.Qt.ToolButtonIconOnly)
        self.theme_toggle.setIcon(qta.icon("ri.moon-line", color="black"))
        self.theme_toggle.setIconSize(QtCore.QSize(20, 20))
        self.theme_toggle.setToolTip("Toggle Theme")
        self.theme_toggle.clicked.connect(self._on_theme_toggle)
        lay.addWidget(self.theme_toggle)

        self._button_group.buttonClicked[int].connect(self.pageRequested.emit)
    
    def _update_menu_item_state(self, index: int):
        btn = self._button_group.button(index)
        if btn:
            btn.setChecked(True)

    def updateColorsBasedOnTheme(self):
        self.theme_toggle.setIcon(qta.icon("ri.sun-line", color="white") if self._is_dark_mode else qta.icon("ri.moon-line", color="black"))

        # Update icon colors of each menu items
        icon_color = "black" if not self._is_dark_mode else "white"
        for btn in self._button_group.buttons():
            icon_name = btn.property("icon_name")
            btn.setIcon(qta.icon(icon_name, color=icon_color))

    def _on_theme_toggle(self):
        self._is_dark_mode = not self._is_dark_mode
        self._settings.set('theme', 'dark' if self._is_dark_mode else 'light')
        self.updateColorsBasedOnTheme()

        # Trigger listeners
        self.themeToggled.emit(self._is_dark_mode)

    def eventFilter(self, obj, event):
        if obj == self.parent() and event.type() == QtCore.QEvent.Resize:
            self.setFixedHeight(obj.height())
        return super().eventFilter(obj, event)
