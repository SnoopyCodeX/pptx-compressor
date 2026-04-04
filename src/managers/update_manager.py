import os
from pathlib import Path

from PyQt5 import QtCore

from src.constants import APP_NAME, APP_VERSION
from src.utils import AdaptiveDownloader
from src.workers import UpdateCheckWorker

class UpdateManager(QtCore.QObject):
    check_started = QtCore.pyqtSignal()
    update_available = QtCore.pyqtSignal(dict)
    update_not_available = QtCore.pyqtSignal(str)
    check_failed = QtCore.pyqtSignal(str)

    download_started = QtCore.pyqtSignal(dict)
    download_status = QtCore.pyqtSignal(str)
    download_progress = QtCore.pyqtSignal(int, int, float, float)
    download_finished = QtCore.pyqtSignal(bool, str)
    download_failed = QtCore.pyqtSignal(str)

    DEFAULT_API_URL = "https://api.github.com/repos/SnoopyCodeX/pptx-compressor/releases/latest"

    def __init__(self, settings, logger):
        super().__init__()
        self._settings = settings
        self._logger = logger
        self._check_thread = None
        self._check_worker = None
        self._downloader = None
        self._latest_update_info = None

        app_dir = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / APP_NAME
        self._update_dir = app_dir / "updates"
        self._update_dir.mkdir(parents=True, exist_ok=True)

    def check_for_updates(self):
        if self._check_thread is not None:
            return

        api_url = self._settings.get("update_api_url", self.DEFAULT_API_URL)
        include_prerelease = bool(self._settings.get("include_pre_release_updates", False))
        self.check_started.emit()

        self._check_thread = QtCore.QThread()
        self._check_worker = UpdateCheckWorker(api_url, APP_VERSION, include_prerelease)
        self._check_worker.moveToThread(self._check_thread)

        self._check_thread.started.connect(self._check_worker.run)
        self._check_worker.finished.connect(self._on_check_finished)
        self._check_worker.failed.connect(self._on_check_failed)
        self._check_worker.finished.connect(self._check_thread.quit)
        self._check_worker.failed.connect(self._check_thread.quit)
        self._check_thread.finished.connect(self._cleanup_check_thread)
        self._check_thread.start()

    def start_download(self):
        if not self._latest_update_info or not self._latest_update_info.get("download_url"):
            self.download_failed.emit("Missing update download information.")
            return

        info = self._latest_update_info
        target_path = str(self._update_dir / info["filename"])
        expected_size = int(info.get("size") or 0)

        # If installer is already fully downloaded from previous run, reuse it.
        if os.path.exists(target_path) and expected_size > 0:
            if os.path.getsize(target_path) == expected_size:
                self.download_finished.emit(True, target_path)
                return

        self.download_started.emit(info)

        self._downloader = AdaptiveDownloader(
            info["download_url"],
            target_path,
            tmp_dir=str(self._update_dir),
            min_workers=2,
            max_workers=8,
        )
        self._downloader.status.connect(self.download_status.emit)
        self._downloader.progress.connect(self.download_progress.emit)
        self._downloader.error.connect(self.download_failed.emit)
        self._downloader.finished.connect(self.download_finished.emit)
        self._downloader.start()

    def _on_check_finished(self, payload: dict):
        self._latest_update_info = payload if payload.get("has_update") else None
        if payload.get("has_update"):
            self.update_available.emit(payload)
        else:
            reason = payload.get("reason") or "No updates available."
            self.update_not_available.emit(reason)

    def _on_check_failed(self, message: str):
        self.check_failed.emit(message)

    def _cleanup_check_thread(self):
        self._check_worker = None
        self._check_thread = None
