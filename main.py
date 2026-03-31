from pathlib import Path
import traceback
from PyQt5 import QtWidgets, QtGui, QtCore
import sys, atexit, os

from src.constants import APP_AUTHOR, APP_AUTHOR_DOMAIN, APP_NAME, APP_VERSION, CX_FREEZE_ICON, DARK_CSS, LIGHT_CSS
from src.ui.components import StartupSplash
from src.ui.gui import PPTXCompressorWindow
from src.utils import add_window_shadow, is_windows_11
from src.managers import LogManager, SettingsManager, UpdateManager

if __name__ == "__main__":
    settings = SettingsManager()
    logger = LogManager()

    # Cleanup *.tmp files on exit
    def cleanup_garbage():
        app_dir = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / APP_NAME
        tmp_dir = app_dir / "temp"

        for tmp_file in tmp_dir.glob("*.tmp"):
            tmp_file.unlink(missing_ok=True)

    atexit.register(cleanup_garbage)

    # --- Global exception handler (for Qt signals/slots + timers) ---
    def qt_excepthook(exctype, value, tb):
        error_msg = "".join(traceback.format_exception(exctype, value, tb))
        print(f"Uncaught exception: {error_msg}")
        logger.error(error_msg)

    sys.excepthook = qt_excepthook

    def _update_css(app: QtWidgets.QApplication, window: PPTXCompressorWindow, is_dark: bool):
        app.setStyleSheet(DARK_CSS if is_dark else LIGHT_CSS)
        settings.set('theme', 'light' if not is_dark else 'dark')
        window._update_ui_component_themes(is_dark)
        QtCore.QTimer.singleShot(0, lambda: add_window_shadow(window.winId().__int__(), dark_mode=is_dark, use_mica=is_windows_11()))

    QtWidgets.QApplication.setStyle('Fusion')
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(APP_AUTHOR)
    app.setOrganizationDomain(APP_AUTHOR_DOMAIN)
    app.setWindowIcon(QtGui.QIcon(":/" + CX_FREEZE_ICON))
    app.setFont(QtGui.QFont("Segoe UI", 10))
    app.setStyleSheet(LIGHT_CSS if settings.get("theme", "light").lower() == 'light' else DARK_CSS)

    window_ref = {"window": None}

    def _launch_main_window():
        if window_ref["window"] is not None:
            return
        window = PPTXCompressorWindow(settings, logger)
        window_ref["window"] = window
        window._update_ui_component_themes(settings.get("theme", "light").lower() == 'dark')
        window.sidebar.themeToggled.connect(lambda is_dark: _update_css(app, window, is_dark))
        window.show()

        # safer: apply shadow after window is shown
        QtCore.QTimer.singleShot(0, lambda: add_window_shadow(window.winId().__int__(), dark_mode=False, use_mica=is_windows_11()))

    update_manager = UpdateManager(settings, logger)
    current_theme = str(settings.get("theme", "light")).strip().lower()
    is_dark_theme = current_theme == "dark"
    splash = StartupSplash(
        icon_path=os.path.join(getattr(sys, "_MEIPASS", os.path.abspath(".")), "assets", "icon.png"),
        is_dark=is_dark_theme
    )
    splash.show_boot_phase()
    splash.show()

    def _close_splash_and_launch():
        splash.close()
        _launch_main_window()

    def _launch_installer_and_exit(installer_path: str):
        try:
            logger.info(f"Launching installer: {installer_path}")
            os.startfile(installer_path)
            app.quit()
        except Exception as e:
            logger.error(f"Failed to launch installer: {e}")
            splash.show_error_and_continue("Unable to launch installer. Continue to app.")

    def _start_update_check():
        should_check = bool(settings.get("check_updates_on_startup", True))
        if not should_check:
            splash.show_no_update()
            QtCore.QTimer.singleShot(500, _close_splash_and_launch)
            return
        update_manager.check_for_updates()

    update_manager.check_started.connect(splash.show_checking_phase)

    def _on_update_available(info: dict):
        auto_update_enabled = bool(settings.get("auto_update_enabled", True))
        size = int(info.get("size") or 0)
        size_text = f"{size / (1024 * 1024):.2f} MB" if size > 0 else "Unknown size"

        if not auto_update_enabled:
            splash.show_update_prompt(info.get("latest_version", "new"), size_text)
            return

        splash.show_update_found(info.get("latest_version", "new"), size_text)
        update_manager.start_download()

    update_manager.update_available.connect(_on_update_available)

    def _on_no_update(reason: str):
        logger.info(f"No update available: {reason}")
        splash.show_no_update()
        QtCore.QTimer.singleShot(500, _close_splash_and_launch)

    update_manager.update_not_available.connect(_on_no_update)

    def _on_update_check_failed(message: str):
        logger.warning(f"Update check failed: {message}")
        splash.show_error_and_continue("Could not check for update. You can continue safely.")

    update_manager.check_failed.connect(_on_update_check_failed)

    update_manager.download_status.connect(splash.show_download_status)
    update_manager.download_progress.connect(splash.update_download_metrics)
    update_manager.download_started.connect(
        lambda info: splash.show_update_found(
            info.get("latest_version", "new"),
            f"{int(info.get('size') or 0) / (1024 * 1024):.2f} MB" if int(info.get("size") or 0) > 0 else "Unknown size",
        )
    )

    def _on_download_failed(message: str):
        logger.warning(f"Update download failed: {message}")
        splash.show_error_and_continue("Update download failed. Continue to app.")

    update_manager.download_failed.connect(_on_download_failed)

    def _on_download_finished(success: bool, installer_path: str):
        if success:
            splash.show_download_complete()
            QtCore.QTimer.singleShot(700, lambda: _launch_installer_and_exit(installer_path))
        else:
            splash.show_error_and_continue("Download did not complete. Continue to app.")

    update_manager.download_finished.connect(_on_download_finished)
    splash.continue_requested.connect(_close_splash_and_launch)
    splash.install_requested.connect(update_manager.start_download)

    # Show normal splash briefly before update-check stage.
    QtCore.QTimer.singleShot(700, _start_update_check)

    sys.exit(app.exec_())