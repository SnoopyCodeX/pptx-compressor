import hashlib
import requests
from PyQt5 import QtCore

class DllCheckWorker(QtCore.QObject):
    """Worker that runs the DLL existence/integrity check + fetches download info."""
    finished = QtCore.pyqtSignal(dict)  # {"needs_download": bool, ...}
    failed = QtCore.pyqtSignal(str)

    DLL_ASSET_NAME = "pptx_compressor.dll"
    API_URL = "https://api.github.com/repos/SnoopyCodeX/pptx-compressor/releases/latest"

    def __init__(self, dll_path: str):
        super().__init__()
        self.dll_path = dll_path

    @QtCore.pyqtSlot()
    def run(self):
        try:
            result = self._check()
            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(str(e))

    def _check(self) -> dict:
        # Fetch release info from GitHub
        resp = requests.get(self.API_URL, timeout=(8, 20))
        resp.raise_for_status()
        payload = resp.json()

        assets = payload.get("assets") or []
        dll_asset = next(
            (a for a in assets if str(a.get("name", "")).lower() == self.DLL_ASSET_NAME),
            None,
        )

        if dll_asset is None:
            raise RuntimeError(
                "Could not find pptx_compressor.dll in the latest GitHub Release assets. "
                "Please report this issue to the developer."
            )

        expected_size = int(dll_asset.get("size") or 0)
        download_url = dll_asset.get("browser_download_url", "")
        # GitHub provides sha256 digest in format "sha256:<hash>"
        digest_raw = dll_asset.get("digest", "")
        expected_sha256 = ""
        if digest_raw and ":" in digest_raw:
            expected_sha256 = digest_raw.split(":", 1)[1]

        # Check if DLL already exists and is valid
        if os.path.exists(self.dll_path) and expected_size > 0:
            actual_size = os.path.getsize(self.dll_path)
            if actual_size == expected_size:
                # Size matches — verify SHA-256 if available
                if expected_sha256:
                    actual_sha256 = self._compute_sha256(self.dll_path)
                    if actual_sha256 == expected_sha256:
                        return {"needs_download": False}
                    # Hash mismatch → needs re-download
                else:
                    # No hash available, size match is good enough
                    return {"needs_download": False}

        return {
            "needs_download": True,
            "download_url": download_url,
            "filename": self.DLL_ASSET_NAME,
            "size": expected_size,
            "sha256": expected_sha256,
        }

    @staticmethod
    def _compute_sha256(path: str) -> str:
        sha = hashlib.sha256()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(1024 * 1024)  # 1 MiB slices
                if not chunk:
                    break
                sha.update(chunk)
        return sha.hexdigest()