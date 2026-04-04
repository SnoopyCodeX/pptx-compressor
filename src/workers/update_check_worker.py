from packaging.version import Version, InvalidVersion
from PyQt5 import QtCore
import requests

class UpdateCheckWorker(QtCore.QObject):
    finished = QtCore.pyqtSignal(dict)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, api_url: str, current_version: str, include_prerelease: bool):
        super().__init__()
        self.api_url = api_url
        self.current_version = current_version
        self.include_prerelease = include_prerelease

    @QtCore.pyqtSlot()
    def run(self):
        try:
            release = self._fetch_release()
            self.finished.emit(release)
        except Exception as e:
            self.failed.emit(str(e))

    def _fetch_release(self) -> dict:
        response = requests.get(self.api_url, timeout=(8, 20))
        response.raise_for_status()
        payload = response.json()
        tag_name = str(payload.get("tag_name", "")).strip()
        latest_version = tag_name.lstrip("vV")
        if not latest_version:
            raise RuntimeError("Update metadata is missing a valid version tag.")

        try:
            current = Version(self.current_version)
            latest = Version(latest_version)
        except InvalidVersion as e:
            raise RuntimeError(f"Invalid version value in update metadata: {e}") from e

        prerelease = bool(payload.get("prerelease", False))
        if prerelease and not self.include_prerelease:
            return {"has_update": False, "reason": "Latest release is pre-release."}

        assets = payload.get("assets") or []
        installer_asset = next(
            (
                asset for asset in assets
                if str(asset.get("name", "")).lower().endswith((".exe", ".msi"))
            ),
            None,
        )

        if latest <= current:
            return {"has_update": False, "latest_version": latest_version}
        if not installer_asset:
            return {"has_update": False, "reason": "No downloadable installer asset was found."}

        return {
            "has_update": True,
            "latest_version": latest_version,
            "name": payload.get("name") or f"v{latest_version}",
            "notes": payload.get("body", ""),
            "download_url": installer_asset.get("browser_download_url", ""),
            "filename": installer_asset.get("name", f"{APP_NAME}-update.exe"),
            "size": int(installer_asset.get("size") or 0),
        }