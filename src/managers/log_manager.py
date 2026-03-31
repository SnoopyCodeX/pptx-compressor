import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler
import os

from src.constants import APP_NAME

class LogManager:
    def __init__(self, logfile="app.log", max_size=5*1024*1024, backup_count=3):
        """Initialize log manager with rotation."""
        log_dir = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / APP_NAME / "logs"
        os.makedirs(log_dir, exist_ok=True)

        self.logger = logging.getLogger("AppLogger")
        self.logger.setLevel(logging.DEBUG)

        handler = RotatingFileHandler(os.path.join(log_dir, logfile), maxBytes=max_size, backupCount=backup_count, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        handler.setFormatter(formatter)

        if not self.logger.handlers:  # avoid duplicate handlers if reinitialized
            self.logger.addHandler(handler)

    def info(self, msg):
        self.logger.info(msg)

    def warning(self, msg):
        self.logger.warning(msg)

    def error(self, msg):
        self.logger.error(msg)

    def debug(self, msg):
        self.logger.debug(msg)

    def log(self, level, msg):
        match level:
            case "info":
                self.info(msg)
            case "warn":
                self.warning(msg)
            case "error":
                self.error(msg)
            case "debug":
                self.debug(msg)
            case _:
                self.debug(msg)
            