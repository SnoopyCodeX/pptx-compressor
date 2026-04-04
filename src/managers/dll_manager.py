import os
import sys
import shutil
import subprocess
from pathlib import Path
from PyQt5 import QtCore

from src.constants import APP_NAME
from src.utils import AdaptiveDownloader
from src.workers import DllCheckWorker

class DllManager(QtCore.QObject):
    """
    Manages first-launch download of pptx_compressor.dll.

    Flow:
      1. Call check_dll() — emits dll_already_present or dll_download_needed.
      2. If download needed, call start_download() — emits progress/status/finished signals.
    """

    # Phase 1: check
    dll_check_started = QtCore.pyqtSignal()
    dll_already_present = QtCore.pyqtSignal()
    dll_download_needed = QtCore.pyqtSignal(dict)
    dll_check_failed = QtCore.pyqtSignal(str)

    # Phase 2: download
    dll_download_started = QtCore.pyqtSignal(dict)
    dll_download_progress = QtCore.pyqtSignal(int, int, float, float)
    dll_download_status = QtCore.pyqtSignal(str)
    dll_download_finished = QtCore.pyqtSignal(bool)
    dll_download_failed = QtCore.pyqtSignal(str)

    def __init__(self, logger=None):
        super().__init__()
        self._logger = logger
        self._check_thread = None
        self._check_worker = None
        self._downloader = None
        self._download_info = None

        self._dll_path = self._resolve_dll_path()

        # Temp dir for partial downloads
        app_dir = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / APP_NAME
        self._tmp_dir = app_dir / "temp"
        self._tmp_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _resolve_dll_path() -> str:
        """Return the path where the DLL should live."""
        dll_name = "pptx_compressor.dll"
        if getattr(sys, "frozen", False):
            # Production: same directory as the exe
            return os.path.join(os.path.dirname(sys.executable), dll_name)
        else:
            # Dev: <project_root>/shared/pptx_compressor.dll
            project_root = os.path.dirname(os.path.abspath(sys.argv[0]))
            return os.path.join(project_root, "shared", dll_name)

    @property
    def dll_path(self) -> str:
        return self._dll_path

    def is_dll_present(self) -> bool:
        """Quick check — does the file exist at all? (No integrity check.)"""
        return os.path.isfile(self._dll_path)

    # ------------------------------------------------------------------ #
    #  Phase 1: Check
    # ------------------------------------------------------------------ #
    def check_dll(self):
        """Start an async check for DLL presence + integrity."""
        if self._check_thread is not None:
            return

        self.dll_check_started.emit()

        self._check_thread = QtCore.QThread()
        self._check_worker = DllCheckWorker(self._dll_path)
        self._check_worker.moveToThread(self._check_thread)

        self._check_thread.started.connect(self._check_worker.run)
        self._check_worker.finished.connect(self._on_check_finished)
        self._check_worker.failed.connect(self._on_check_failed)
        self._check_worker.finished.connect(self._check_thread.quit)
        self._check_worker.failed.connect(self._check_thread.quit)
        self._check_thread.finished.connect(self._cleanup_check_thread)
        self._check_thread.start()

    def _on_check_finished(self, payload: dict):
        if payload.get("needs_download"):
            self._download_info = payload
            self.dll_download_needed.emit(payload)
        else:
            if self._logger:
                self._logger.info("pptx_compressor.dll is present and valid.")
            self.dll_already_present.emit()

    def _on_check_failed(self, message: str):
        if self._logger:
            self._logger.warning(f"DLL check failed: {message}")
        self.dll_check_failed.emit(message)

    def _cleanup_check_thread(self):
        self._check_worker = None
        self._check_thread = None

    # ------------------------------------------------------------------ #
    #  Phase 2: Download
    # ------------------------------------------------------------------ #
    def start_download(self):
        """Begin (or resume) the DLL download."""
        if not self._download_info or not self._download_info.get("download_url"):
            self.dll_download_failed.emit("Missing download information for pptx_compressor.dll.")
            return

        info = self._download_info
        self.dll_download_started.emit(info)

        # Download to a temp location first (user-writable), then copy
        # to the install dir (may need UAC elevation for Program Files).
        self._temp_dll_path = str(self._tmp_dir / "pptx_compressor.dll")

        self._downloader = AdaptiveDownloader(
            info["download_url"],
            self._temp_dll_path,
            tmp_dir=str(self._tmp_dir),
            min_workers=2,
            max_workers=8,
        )
        self._downloader.status.connect(self.dll_download_status.emit)
        self._downloader.progress.connect(self.dll_download_progress.emit)
        self._downloader.error.connect(self.dll_download_failed.emit)
        self._downloader.finished.connect(self._on_download_finished)
        self._downloader.start()

    def _on_download_finished(self, success: bool, path: str):
        if not success:
            if self._logger:
                self._logger.warning("DLL download did not complete.")
            self.dll_download_finished.emit(False)
            return

        # Verify integrity
        expected_sha256 = (self._download_info or {}).get("sha256", "")
        if expected_sha256:
            actual = _DllCheckWorker._compute_sha256(path)
            if actual != expected_sha256:
                if self._logger:
                    self._logger.error("DLL SHA-256 mismatch after download!")
                try:
                    os.remove(path)
                except OSError:
                    pass
                self.dll_download_failed.emit(
                    "Downloaded file failed integrity check. Please restart the app to retry."
                )
                self.dll_download_finished.emit(False)
                return

        # Copy from temp to install directory (may need elevation)
        self.dll_download_status.emit("Installing components...")
        if self._dll_path != path:
            copy_ok = self._copy_to_install_dir(path, self._dll_path)
            if not copy_ok:
                self.dll_download_failed.emit(
                    "Failed to install compression tools.\n"
                    "The UAC prompt may have been declined or timed out."
                )
                self.dll_download_finished.emit(False)
                return

        if self._logger:
            self._logger.info("pptx_compressor.dll downloaded, verified, and installed successfully.")
        self.dll_download_finished.emit(True)

    # ------------------------------------------------------------------ #
    #  Elevated copy helpers
    # ------------------------------------------------------------------ #
    def _copy_to_install_dir(self, src: str, dst: str) -> bool:
        """Copy src to dst, requesting UAC elevation if a normal copy fails."""
        # Try normal copy first (works in dev mode or non-protected dirs)
        try:
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst)
            self._cleanup_temp_dll(src)
            return True
        except (PermissionError, OSError) as e:
            if self._logger:
                self._logger.info(f"Normal copy failed ({e}), requesting UAC elevation...")

        # Elevated copy via batch file + PowerShell Start-Process -Verb RunAs
        return self._elevated_copy(src, dst)

    def _elevated_copy(self, src: str, dst: str) -> bool:
        """Copy a file using an elevated (admin) process with UAC prompt."""
        bat_path = str(self._tmp_dir / "_elevate_copy.bat")
        try:
            with open(bat_path, "w") as f:
                f.write(f'@echo off\ncopy /Y "{src}" "{dst}"\n')

            # Start-Process -Verb RunAs triggers the UAC dialog.
            # -Wait blocks until the elevated process exits.
            ps_cmd = (
                f'Start-Process "{bat_path}"'
                f' -Verb RunAs -Wait -WindowStyle Hidden'
            )
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=120,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

            if os.path.isfile(dst):
                self._cleanup_temp_dll(src)
                return True

            if self._logger:
                self._logger.error("Elevated copy did not produce the destination file.")
            return False
        except subprocess.TimeoutExpired:
            if self._logger:
                self._logger.error("UAC elevation timed out.")
            return False
        except Exception as e:
            if self._logger:
                self._logger.error(f"Elevated copy failed: {e}")
            return False
        finally:
            try:
                os.remove(bat_path)
            except OSError:
                pass

    def _cleanup_temp_dll(self, temp_path: str):
        """Remove the temporary DLL after successful install."""
        try:
            if os.path.isfile(temp_path):
                os.remove(temp_path)
        except OSError:
            pass
