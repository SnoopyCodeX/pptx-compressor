from PyQt5 import QtCore, QtGui, QtWidgets


class StartupSplash(QtWidgets.QWidget):
    continue_requested = QtCore.pyqtSignal()
    install_requested = QtCore.pyqtSignal()
    retry_dll_requested = QtCore.pyqtSignal()
    quit_requested = QtCore.pyqtSignal()

    def __init__(self, icon_path: str, is_dark: bool = False, parent=None):
        super().__init__(parent)
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint)
        self.setFixedSize(540, 320)
        self.setObjectName("StartupSplash")
        self._build_ui(icon_path)
        self.set_theme(is_dark)

    def _build_ui(self, icon_path: str):
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(0)

        card = QtWidgets.QFrame()
        card.setObjectName("SplashCard")
        card_lay = QtWidgets.QVBoxLayout(card)
        card_lay.setContentsMargins(24, 20, 24, 20)
        card_lay.setSpacing(10)
        root.addWidget(card)

        icon = QtWidgets.QLabel()
        icon.setFixedSize(72, 72)
        pix = QtGui.QPixmap(icon_path)
        if not pix.isNull():
            icon.setPixmap(pix.scaled(72, 72, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        icon.setAlignment(QtCore.Qt.AlignCenter)
        card_lay.addWidget(icon, 0, QtCore.Qt.AlignHCenter)

        self.title_label = QtWidgets.QLabel("PPTX Compressor")
        self.title_label.setObjectName("SplashTitle")
        tf = self.title_label.font()
        tf.setPointSize(18)
        tf.setBold(True)
        self.title_label.setFont(tf)
        self.title_label.setAlignment(QtCore.Qt.AlignCenter)
        card_lay.addWidget(self.title_label)

        self.subtitle_label = QtWidgets.QLabel("Preparing app...")
        self.subtitle_label.setObjectName("SplashSubtitle")
        self.subtitle_label.setAlignment(QtCore.Qt.AlignCenter)
        card_lay.addWidget(self.subtitle_label)

        self.status_label = QtWidgets.QLabel("Starting...")
        self.status_label.setObjectName("SplashStatus")
        self.status_label.setAlignment(QtCore.Qt.AlignCenter)
        card_lay.addWidget(self.status_label)

        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        card_lay.addWidget(self.progress_bar)

        details = QtWidgets.QHBoxLayout()
        self.speed_label = QtWidgets.QLabel("Speed: -")
        self.speed_label.setObjectName("SplashMeta")
        self.eta_label = QtWidgets.QLabel("ETA: -")
        self.eta_label.setObjectName("SplashMeta")
        self.bytes_label = QtWidgets.QLabel("Downloaded: 0 B / 0 B")
        self.bytes_label.setObjectName("SplashMeta")
        details.addWidget(self.speed_label)
        details.addWidget(self.eta_label)
        details.addWidget(self.bytes_label, 1, QtCore.Qt.AlignRight)
        card_lay.addLayout(details)

        self.release_note_label = QtWidgets.QLabel("")
        self.release_note_label.setObjectName("SplashMeta")
        self.release_note_label.setWordWrap(True)
        self.release_note_label.setAlignment(QtCore.Qt.AlignCenter)
        card_lay.addWidget(self.release_note_label)

        action_row = QtWidgets.QHBoxLayout()
        action_row.setSpacing(10)
        self.continue_button = QtWidgets.QPushButton("Continue")
        self.continue_button.clicked.connect(self.continue_requested.emit)
        self.continue_button.setVisible(False)
        self.install_button = QtWidgets.QPushButton("Install Update")
        self.install_button.clicked.connect(self.install_requested.emit)
        self.install_button.setVisible(False)
        action_row.addStretch(1)
        action_row.addWidget(self.continue_button)
        action_row.addWidget(self.install_button)
        action_row.addStretch(1)
        card_lay.addLayout(action_row)
        self._hide_metrics()

    def show_boot_phase(self):
        self.subtitle_label.setText("Preparing app...")
        self.status_label.setText("Loading interface...")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(15)
        self.release_note_label.setText("")
        self._hide_action_buttons()
        self._hide_metrics()

    def show_checking_phase(self):
        self._restore_default_button_signals()
        self.subtitle_label.setText("Checking for update...")
        self.status_label.setText("Looking for the latest release...")
        self.progress_bar.setRange(0, 0)
        self.release_note_label.setText("")
        self._hide_action_buttons()
        self._hide_metrics()

    def show_update_found(self, version_text: str, size_text: str):
        self.subtitle_label.setText("Update available")
        self.status_label.setText("Downloading update package...")
        self.progress_bar.setRange(0, 100)
        self.release_note_label.setText(f"Version {version_text} • {size_text}")
        self.progress_bar.setValue(30)
        self._show_metrics()
        self._hide_action_buttons()

    def show_update_prompt(self, version_text: str, size_text: str):
        self.subtitle_label.setText("Update available")
        self.status_label.setText("Install now or continue with current version.")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.release_note_label.setText(f"Version {version_text} • {size_text}")
        self._hide_metrics()
        self.continue_button.setVisible(True)
        self.continue_button.setText("Continue Current Version")
        self.install_button.setVisible(True)

    def update_download_metrics(self, downloaded: int, total: int, speed_bps: float, eta_seconds: float):
        progress = int((downloaded / total) * 100) if total else 0
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(max(0, min(100, progress)))
        self.speed_label.setText(f"Speed: {self._format_speed(speed_bps)}")
        self.eta_label.setText(f"ETA: {self._format_eta(eta_seconds)}")
        self.bytes_label.setText(f"Downloaded: {self._format_bytes(downloaded)} / {self._format_bytes(total)}")
        self._show_metrics()

    def show_download_status(self, message: str):
        self.status_label.setText(message)

    def show_download_complete(self):
        self.subtitle_label.setText("Update downloaded")
        self.status_label.setText("Restarting app to install update...")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self._hide_action_buttons()
        self._show_metrics()

    def show_no_update(self):
        self.subtitle_label.setText("You're up to date")
        self.status_label.setText("Launching app...")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self._hide_action_buttons()
        self._hide_metrics()

    def show_error_and_continue(self, message: str):
        self.subtitle_label.setText("Update check failed")
        self.status_label.setText(message)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self._hide_metrics()
        self.continue_button.setVisible(True)
        self.continue_button.setText("Continue Without Updating")
        self.install_button.setVisible(False)

    # ---- DLL download phases ----

    def show_dll_check_phase(self):
        self.subtitle_label.setText("Checking required components...")
        self.status_label.setText("Verifying compression tools...")
        self.progress_bar.setRange(0, 0)  # indeterminate
        self.release_note_label.setText("")
        self._hide_action_buttons()
        self._hide_metrics()

    def show_dll_download_phase(self, size_text: str):
        self.subtitle_label.setText("Downloading required components")
        self.status_label.setText("Downloading compression tools...")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.release_note_label.setText(f"pptx_compressor.dll • {size_text}")
        self._show_metrics()
        self._hide_action_buttons()

    def show_dll_download_complete(self):
        self.subtitle_label.setText("Components ready")
        self.status_label.setText("All required components are installed!")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self._hide_action_buttons()
        self._hide_metrics()

    def show_dll_error(self, message: str):
        self.subtitle_label.setText("Download failed")
        self.status_label.setText(message)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._hide_metrics()

        # Rewire buttons for DLL retry/quit
        self.continue_button.setVisible(True)
        self.continue_button.setText("Retry Download")
        try:
            self.continue_button.clicked.disconnect()
        except TypeError:
            pass
        self.continue_button.clicked.connect(self.retry_dll_requested.emit)

        self.install_button.setVisible(True)
        self.install_button.setText("Quit")
        try:
            self.install_button.clicked.disconnect()
        except TypeError:
            pass
        self.install_button.clicked.connect(self.quit_requested.emit)


    def set_theme(self, is_dark: bool):
        if is_dark:
            self.setStyleSheet(
                """
                QWidget#StartupSplash {
                    background-color: #313338;
                    border: 1px solid #42454a;
                    border-radius: 12px;
                }
                QFrame#SplashCard {
                    background-color: #2b2d31;
                    border: 1px solid #3f4147;
                    border-radius: 10px;
                }
                QLabel { color: #dbdee1; }
                QLabel#SplashTitle { color: #ffffff; font-size: 22px; font-weight: 700; }
                QLabel#SplashSubtitle { color: #b5bac1; font-size: 11pt; }
                QLabel#SplashStatus { color: #f2f3f5; font-size: 10pt; }
                QLabel#SplashMeta { color: #9ca3af; font-size: 9pt; }
                QProgressBar {
                    border: 1px solid #454952;
                    border-radius: 6px;
                    background: #1f2125;
                    min-height: 14px;
                    max-height: 14px;
                    text-align: center;
                    color: #cdd6f4;
                }
                QProgressBar::chunk {
                    border-radius: 5px;
                    background-color: #5865f2;
                }
                QPushButton {
                    background: #5865f2;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 8px 14px;
                    min-width: 150px;
                }
                QPushButton:hover { background: #4752c4; }
                """
            )
            return

        self.setStyleSheet(
            """
            QWidget#StartupSplash {
                background-color: #f3f4f6;
                border: 1px solid #d1d5db;
                border-radius: 12px;
            }
            QFrame#SplashCard {
                background-color: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 10px;
            }
            QLabel { color: #374151; }
            QLabel#SplashTitle { color: #111827; font-size: 22px; font-weight: 700; }
            QLabel#SplashSubtitle { color: #6b7280; font-size: 11pt; }
            QLabel#SplashStatus { color: #111827; font-size: 10pt; }
            QLabel#SplashMeta { color: #6b7280; font-size: 9pt; }
            QProgressBar {
                border: 1px solid #d1d5db;
                border-radius: 6px;
                background: #f9fafb;
                min-height: 14px;
                max-height: 14px;
                text-align: center;
                color: #1f2937;
            }
            QProgressBar::chunk {
                border-radius: 5px;
                background-color: #2563eb;
            }
            QPushButton {
                background: #2563eb;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 14px;
                min-width: 150px;
            }
            QPushButton:hover { background: #1d4ed8; }
            """
        )

    def _restore_default_button_signals(self):
        """Re-wire buttons back to the default update-phase signals.
        Called when transitioning from DLL error phase → update phase."""
        try:
            self.continue_button.clicked.disconnect()
        except TypeError:
            pass
        self.continue_button.clicked.connect(self.continue_requested.emit)

        try:
            self.install_button.clicked.disconnect()
        except TypeError:
            pass
        self.install_button.clicked.connect(self.install_requested.emit)

    def _hide_action_buttons(self):
        self.continue_button.setVisible(False)
        self.install_button.setVisible(False)

    def _show_metrics(self):
        self.speed_label.setVisible(True)
        self.eta_label.setVisible(True)
        self.bytes_label.setVisible(True)

    def _hide_metrics(self):
        self.speed_label.setVisible(False)
        self.eta_label.setVisible(False)
        self.bytes_label.setVisible(False)

    @staticmethod
    def _format_bytes(value: int) -> str:
        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(max(0, value))
        idx = 0
        while size >= 1024 and idx < len(units) - 1:
            size /= 1024.0
            idx += 1
        return f"{size:.2f} {units[idx]}"

    @staticmethod
    def _format_speed(value: float) -> str:
        return f"{StartupSplash._format_bytes(int(max(0, value)))} /s"

    @staticmethod
    def _format_eta(seconds: float) -> str:
        if seconds == float("inf") or seconds < 0:
            return "∞"
        total = int(seconds)
        mins, secs = divmod(total, 60)
        hrs, mins = divmod(mins, 60)
        if hrs > 0:
            return f"{hrs}h {mins}m"
        if mins > 0:
            return f"{mins}m {secs}s"
        return f"{secs}s"
