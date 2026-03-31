import ctypes, os, re, subprocess, io, sys
from ctypes import wintypes
from typing import Literal
from PIL import Image

from src.constants import DWM_WINDOW_CORNER_PREFERENCE, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND
from .adaptive_downloader import AdaptiveDownloader

# Define the MARGINS struct (used by DwmExtendFrameIntoClientArea)
class MARGINS(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]

def human_readable_size(size: float, decimal_places: int = 2) -> str:
    """Convert file size into human readable format B, KB, MB, GB, and so on..."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if size < 1024:
            return f"{size:.{decimal_places}f} {unit}"
        size /= 1024
    return f"{size:.{decimal_places}f} TB"

def format_timestamp(ts: str) -> str | None:
	"""Format ISO8601 timestamp to 'MMM DD, YYYY - hh:mm AM/PM'"""
	from datetime import datetime

	if not ts:
		return None
	try:
		# Handle trailing Z (Zulu time / UTC)
		if ts.endswith("Z"):
			ts = ts[:-1]
		dt = datetime.fromisoformat(ts)
		return dt.strftime("%b %d, %Y - %I:%M %p")
	except Exception:
		return ts   # fallback to raw if parsing fails

def play_notif_sound(type: Literal["success", "warning", "error", "info"]) -> None:
	"""
	Play a system notification sound depending on type.
	Falls back silently if no sound method available.
	"""
	import sys

	if sys.platform.startswith("win"): # windows
		try:
			import winsound
		except ImportError:
			return

		mapping = {
			"success": winsound.MB_OK,
			"warning": winsound.MB_ICONEXCLAMATION,
			"error":   winsound.MB_ICONHAND,
			"info":    winsound.MB_ICONASTERISK,
		}

		beep_type = mapping.get(type, winsound.MB_OK)
		try:
			winsound.MessageBeep(beep_type)
		except Exception:
			pass

def is_windows_11():
    """Checks if current device is win10 or win11"""
    return sys.getwindowsversion().build >= 22000

def set_rounded_corners(hwnd, preference=DWMWCP_ROUND):
    """Set native rounded corners (Win11 only)."""
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        wintypes.HWND(hwnd),
        DWMWA_WINDOW_CORNER_PREFERENCE,
        ctypes.byref(DWM_WINDOW_CORNER_PREFERENCE(preference)),
        ctypes.sizeof(DWM_WINDOW_CORNER_PREFERENCE)
    )

def add_window_shadow(hwnd: int, dark_mode: bool = False, use_mica: bool = False):
    """
    Enable native DWM shadow (Win10+) and optional Mica backdrop (Win11 only).
    
    Args:
        hwnd: Window handle (int).
        dark_mode: True = dark mode, False = light mode.
        use_mica: If True and on Win11, enables Mica backdrop.
    """
    dwmapi = ctypes.windll.dwmapi

    # ---- Always enable shadow (Win10/11) ----
    DWMWA_NCRENDERING_POLICY = 2
    DWMNCRP_ENABLED = 2
    dwmapi.DwmSetWindowAttribute(
        hwnd,
        DWMWA_NCRENDERING_POLICY,
        ctypes.byref(ctypes.c_int(DWMNCRP_ENABLED)),
        ctypes.sizeof(ctypes.c_int),
    )

    # Extend frame into client area for shadow
    margins = MARGINS(-1, -1, -1, -1)
    dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))

    # ---- Dark / Light mode (Win10+ supports this) ----
    DWMWA_USE_IMMERSIVE_DARK_MODE = 20
    mode = ctypes.c_int(1 if dark_mode else 0)
    dwmapi.DwmSetWindowAttribute(
        hwnd,
        DWMWA_USE_IMMERSIVE_DARK_MODE,
        ctypes.byref(mode),
        ctypes.sizeof(mode),
    )

    # ---- Windows 11 Mica backdrop ----
    if use_mica and is_windows_11():
        DWMWA_SYSTEMBACKDROP_TYPE = 38
        DWMSBT_MAINWINDOW = 2  # Mica
        dwmapi.DwmSetWindowAttribute(
            hwnd,
            DWMWA_SYSTEMBACKDROP_TYPE,
            ctypes.byref(ctypes.c_int(DWMSBT_MAINWINDOW)),
            ctypes.sizeof(ctypes.c_int),
        )

def bring_window_to_front(window) -> None:
    """
    Make the entire window popup on top of all the current open windows

    May not work in windows if the current window is only being obscured or underneath
    other windows due to window's protocol.
    """
    from PyQt5 import QtCore
    import sys, ctypes

    # Minimize window then maximize it again
    window.showMinimized()
    window.showNormal()

    # Basic Qt raise/activate (good on mac/linux, sometimes not enough on Windows)
    window.raise_()
    window.activateWindow()

    # Windows: force a brief topmost hop, then revert
    if sys.platform.startswith("win"):
        try:
            hwnd = int(window.winId())
            user32 = ctypes.windll.user32
            SWP_NOSIZE     = 0x0001
            SWP_NOMOVE     = 0x0002
            SWP_SHOWWINDOW = 0x0040
            HWND_TOPMOST   = -1
            HWND_NOTOPMOST = -2

            # Allow this process to set foreground
            user32.AllowSetForegroundWindow(-1)

            # Make topmost
            user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)

            # Bring to foreground if allowed by OS focus rules
            user32.SetForegroundWindow(hwnd)

            # Revert topmost shortly after so you don't “stick” above everything
            QtCore.QTimer.singleShot(
                200,
                lambda: user32.SetWindowPos(
                    hwnd, HWND_NOTOPMOST, 0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
                )
            )
        except Exception:
            pass

def flash_taskbar_icon(window, count: int = 5) -> None:
    """Flash the icon of the app in the taskbar to notify user"""
    import sys

    if sys.platform.startswith("win"):
        try:
            import ctypes

            # Constants for FlashWindowEx
            FLASHW_STOP = 0
            FLASHW_CAPTION = 1
            FLASHW_TRAY = 2
            FLASHW_TIMER = 4
            FLASHW_TIMERNOFG = 12
            FLASHW_ALL = FLASHW_TIMERNOFG | FLASHW_TRAY

            class FLASHWINFO(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint),
                            ("hwnd", ctypes.c_void_p),
                            ("dwFlags", ctypes.c_uint),
                            ("uCount", ctypes.c_uint),
                            ("dwTimeout", ctypes.c_uint)]

            fwi = FLASHWINFO()
            fwi.cbSize = ctypes.sizeof(fwi)
            fwi.hwnd = window.winId().__int__()
            fwi.dwFlags = FLASHW_ALL
            fwi.uCount = count  # Flash indefinitely until focus or stop
            fwi.dwTimeout = 0 # Default flash rate

            ctypes.windll.user32.FlashWindowEx(ctypes.byref(fwi))
        except Exception as e:
            print(f"Failed to flash taskbar icon: {str(e)}")

def get_parent_window(targetObject):
    """
    Recursively finds the top-most parent of a QObject or QWidget.
    """
    current_obj = targetObject
    while current_obj.parent() is not None:
        current_obj = current_obj.parent()
    return current_obj


def is_tiff_bw(data: bytes) -> bool:
    """Detect if all pages in a TIFF are effectively black-and-white."""
    with Image.open(io.BytesIO(data)) as img:
        try:
            for frame in range(img.n_frames):
                img.seek(frame)
                if img.mode not in ("1", "L", "LA"):
                    return False
                extrema = img.getextrema()
                # Check if only black-and-white pixels
                if extrema[0] != 0 or extrema[1] != 255:
                    return False
                unique = len(set(img.getdata()))
                if unique > 2:
                    return False
            return True
        except EOFError:
            pass
    return False

def has_alpha(pil_image: Image.Image) -> bool:
    return pil_image.mode in ("RGBA", "LA") or (pil_image.mode == "P" and 'transparency' in pil_image.info)

def is_animated_svg(svg_content: bytes) -> bool:
    """
    Detect if SVG contains animations (SMIL or CSS).
    """
    return bool(re.search(r"<animate|<set|<script|@keyframes|<animateTransform|<animateMotion", svg_content.decode("utf-8", errors="ignore")))

def get_media_duration(ffprobe: str, filepath: str) -> float:
    """Get media duration in seconds using ffprobe"""
    try:
        result = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", filepath],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )
        return float(result.stdout.strip())
    except Exception:
        return 0.0

__all__ = [
    'MARGINS',
    'AdaptiveDownloader'
    'human_readable_size',
    'format_timestamp',
    'play_notif_sound',
    'is_windows_11',
    'set_rounded_corners',
    'add_window_shadow',
    'bring_window_to_front',
    'flash_taskbar_icon',
    'get_parent_window',
    'is_tiff_bw',
    'has_alpha',
    'is_animated_svg',
    'get_media_duration'
]