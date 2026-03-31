from typing import Literal
from PyQt5 import QtWidgets, QtCore, QtGui
from pyqttoast import Toast, ToastPreset
import qtawesome as qta
import os, sys

from src.constants import APP_NAME, APP_TITLE, SOCIAL_FACEBOOK_URL, SOCIAL_GITHUB_URL
from src.controllers import HomePageController, SettingsPageController
from src.ui.components import TitleBar
from src.ui.pages import AboutPage, SettingsPage, HomePage
from src.ui.components.sidebar_menu import SidebarMenu
from src.utils import DWMWCP_ROUND, is_windows_11, play_notif_sound, flash_taskbar_icon, set_rounded_corners
from src.managers import LogManager, SettingsManager

class PPTXCompressorWindow(QtWidgets.QMainWindow):
    def __init__(self, settings: SettingsManager, logger: LogManager):
        super().__init__()
        self.setWindowIcon(QtGui.QIcon(os.path.join(getattr(sys, "_MEIPASS", os.path.abspath(".")), "assets", "icon.png")))
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 780)
        self.setMinimumSize(1220, 780)
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.Window)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground, False)
        self.settings = settings
        self.logger = logger

        self._build_chrome()
        self._init_ui()
        self._init_status_bar()
        self._init_controllers()

        # Apply Win11 native rounded corners
        if is_windows_11():
            hwnd = self.winId().__int__()
            set_rounded_corners(hwnd, DWMWCP_ROUND)

    def nativeEvent(self, eventType, message):
        """
        Handle native Windows events for proper window resizing when frameless.
        """
        if eventType == "windows_generic_MSG":
            from ctypes import wintypes

            msg = wintypes.MSG.from_address(message.__int__())

            if msg.message == 0x0084:  # WM_NCHITTEST
                # If maximized, disable resize hit-test (only allow dragging)
                if self.window().isMaximized():
                    return False, 2  # HTCAPTION

                pos = QtGui.QCursor.pos()
                x = pos.x() - self.frameGeometry().x()
                y = pos.y() - self.frameGeometry().y()
                w, h = self.width(), self.height()
                resize_margin = 8  # thickness of resize border

                # Top-left corner
                if x < resize_margin and y < resize_margin:
                    return True, 13  # HTTOPLEFT
                # Top-right corner
                elif x > w - resize_margin and y < resize_margin:
                    return True, 14  # HTTOPRIGHT
                # Bottom-left corner
                elif x < resize_margin and y > h - resize_margin:
                    return True, 16  # HTBOTTOMLEFT
                # Bottom-right corner
                elif x > w - resize_margin and y > h - resize_margin:
                    return True, 17  # HTBOTTOMRIGHT
                # Left edge
                elif x < resize_margin:
                    return True, 10  # HTLEFT
                # Right edge
                elif x > w - resize_margin:
                    return True, 11  # HTRIGHT
                # Top edge
                elif y < resize_margin:
                    return True, 12  # HTTOP
                # Bottom edge
                elif y > h - resize_margin:
                    return True, 15  # HTBOTTOM
                else:
                    return False, 2  # HTCAPTION (title bar dragging)

        return super().nativeEvent(eventType, message)
    
    def closeEvent(self, event):
        """
        Handle window close event to ensure background threads are properly terminated.
        Prevent closing if compression is ongoing.
        """
        # Prevent closing if compression is ongoing
        if hasattr(self.home_controller._compression_manager, "current_thread") and self.home_controller._compression_manager.current_thread is not None and self.home_controller._compression_manager.current_thread.isRunning():
            # Block close attempt
            self.show_toast("Compression in progress", "Please wait until compression finishes.", 'warn', duration=3000)
            flash_taskbar_icon(self)
            play_notif_sound("error")
            event.ignore()
            return

        # Kill CompressionWorker thread if running
        if hasattr(self.home_controller._compression_manager, "current_thread") and self.home_controller._compression_manager.current_thread is not None:
            try:
                if self.home_controller._compression_manager.current_thread.isRunning():
                    # If worker has a process handle (ffmpeg), terminate it
                    if hasattr(self.home_controller._compression_manager.current_worker, "process") and self.home_controller._compression_manager.current_worker.process:
                        try:
                            self.home_controller._compression_manager.current_worker.stop()
                        except Exception:
                            pass
                    self.home_controller._compression_manager.current_thread.quit()
                    self.home_controller._compression_manager.current_thread.wait()
            except Exception:
                pass

        # Call base closeEvent so window actually closes
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if event.type() == QtCore.QEvent.WindowStateChange:
            if not self.isMinimized():
                self.repaint()
    
    def show_toast(self, title, message, type: Literal['warn', 'error', 'info', 'success'], duration=5000):
        current_theme = self.settings.get('theme', 'light')
        preset = {
            'warn': ToastPreset.WARNING if current_theme == 'light' else ToastPreset.WARNING_DARK,
            'error': ToastPreset.ERROR if current_theme == 'light' else ToastPreset.ERROR_DARK,
            'info': ToastPreset.INFORMATION if current_theme == 'light' else ToastPreset.INFORMATION_DARK,
            'success': ToastPreset.SUCCESS if current_theme == 'light' else ToastPreset.SUCCESS_DARK
        }.get(type)

        toast = Toast(self)
        toast.setTitle(title)
        toast.setText(message)
        toast.applyPreset(preset)
        toast.setDuration(duration)

        toast.setPositionRelativeToWidget(self._central)
        toast.setShowIconSeparator(True)
        toast.setStayOnTop(False)
        toast.show()

    def _build_chrome(self):
        self._central = QtWidgets.QWidget()
        self.setCentralWidget(self._central)

        outer = QtWidgets.QVBoxLayout(self._central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.title_bar = TitleBar(parent=self, title=APP_TITLE)
        outer.addWidget(self.title_bar)

        # Container for rounded edges around content
        self.body = QtWidgets.QFrame()
        self.body.setObjectName("AppBody")
        outer.addWidget(self.body, 1)
        
        self._central.setLayout(outer)

    def _init_ui(self):  
        # Root split: sidebar + stacked pages
        shell = QtWidgets.QHBoxLayout(self.body)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        # Sidebar Menu
        self.sidebar = SidebarMenu(labels={
            "Home": "msc.home",
            "Settings": "msc.settings-gear",
            "About": "msc.info"
        }, settings=self.settings)
        shell.addWidget(self.sidebar, 0)

        # Stacked pages
        self.stack = QtWidgets.QStackedWidget()
        shell.addWidget(self.stack, 1)

        # Create pages
        self.page_home = HomePage(show_toast=self.show_toast)
        self.page_settings = SettingsPage()
        self.page_about = AboutPage(app_icon_path="assets/icon.png")

        self.stack.addWidget(self.page_home)
        self.stack.addWidget(self.page_settings)
        self.stack.addWidget(self.page_about)

        # Sidebar navigation
        self.sidebar.pageRequested.connect(lambda idx: self._animate_to(idx))
        self.sidebar.themeToggled.connect(lambda is_dark: self._update_ui_component_themes(is_dark))

    def _init_status_bar(self):
        status_bar = self.statusBar()
        status_bar.setObjectName("Footer")

        # Left side text
        self.footer_left = QtWidgets.QLabel("Developed by SnoopyCodeX")
        self.footer_left.setObjectName("FooterText")
        status_bar.addWidget(self.footer_left)

        # Social icons (right side)
        def make_link_button(icon_name, icon_color, url):
            btn = QtWidgets.QPushButton()
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.setFlat(True)
            btn.setFixedSize(32, 28)
            btn.setObjectName("SocialIcon")
            btn.setIcon(qta.icon(icon_name, color=icon_color))
            btn.setIconSize(QtCore.QSize(18, 18))
            if url:
                def open_url():
                    QtGui.QDesktopServices.openUrl(QtCore.QUrl(url))
                btn.clicked.connect(open_url)
            return btn

        self.btn_github = make_link_button('ri.github-fill', '#171718', SOCIAL_GITHUB_URL)
        self.btn_facebook = make_link_button('ri.facebook-circle-fill', '#171718', SOCIAL_FACEBOOK_URL)

        self.btn_github.setProperty('social', True)
        self.btn_facebook.setProperty('social', True)

        status_bar.addPermanentWidget(self.btn_github)
        status_bar.addPermanentWidget(self.btn_facebook)
        
    def _init_controllers(self):
        self.home_controller = HomePageController(self.page_home, self.settings, self.logger)
        self.settings_controller = SettingsPageController(self.page_settings, self.settings, self.logger)

    def _update_ui_component_themes(self, is_dark: bool):
        self.title_bar.updateColorsBasedOnTheme(is_dark)
        self.page_home.updateColorsBasedOnTheme(is_dark)
        self.sidebar.updateColorsBasedOnTheme()
        self.btn_github.setIcon(qta.icon('ri.github-fill', color='#171718' if not is_dark else 'white'))
        self.btn_facebook.setIcon(qta.icon('ri.facebook-circle-fill', color='#171718' if not is_dark else 'white'))

    def _animate_to(self, index: int):
        """Slide animation between pages."""
        current = self.stack.currentIndex()
        if index == current:
            return
        old = self.stack.currentWidget()
        self.stack.setCurrentIndex(index)
        new = self.stack.currentWidget()

        direction = 1 if index > current else -1
        w = self.stack.width()

        new.move(direction * w, 0)
        new.show()

        # animate both widgets
        anim_old = QtCore.QPropertyAnimation(old, b"pos", self)
        anim_old.setDuration(220)
        anim_old.setEasingCurve(QtCore.QEasingCurve.InOutCubic)
        anim_old.setStartValue(old.pos())
        anim_old.setEndValue(QtCore.QPoint(-direction * w, 0))

        anim_new = QtCore.QPropertyAnimation(new, b"pos", self)
        anim_new.setDuration(220)
        anim_new.setEasingCurve(QtCore.QEasingCurve.InOutCubic)
        anim_new.setStartValue(new.pos())
        anim_new.setEndValue(QtCore.QPoint(0, 0))

        grp = QtCore.QParallelAnimationGroup(self)
        grp.addAnimation(anim_old)
        grp.addAnimation(anim_new)
        grp.start()
        self._page_anim = grp