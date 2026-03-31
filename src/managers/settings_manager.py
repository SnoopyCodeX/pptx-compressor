import json
import os
from pathlib import Path
from threading import Lock

from src.constants import APP_NAME

class SettingsManager:
    def __init__(self, filename="settings.json"):
        app_dir = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / APP_NAME
        self.filepath = app_dir / filename
        self.lock = Lock()
        self.settings = {}
        self._load()

    def _load(self):
        """Load settings from file or initialize empty if not found."""
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    self.settings = json.load(f)
            except Exception:
                self.settings = {}
        else:
            self.settings = {}

    def save(self):
        """Persist settings to file."""
        with self.lock:
            os.makedirs(os.path.dirname(self.filepath) or ".", exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=4)

    def get(self, key, default=None):
        return self.settings.get(key, default)

    def set(self, key, value):
        self.settings[key] = value
        self.save()

    def remove(self, key):
        if key in self.settings:
            del self.settings[key]
            self.save()
