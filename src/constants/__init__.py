from ctypes import wintypes


APP_NAME = "PPTX Compressor"
APP_VERSION = "1.1.0"
APP_TITLE = f"PPTX Compressor — v{APP_VERSION}"
APP_AUTHOR = "SnoopyCodeX"
APP_COPYRIGHT = "Copyright (C) 2025 SnoopyCodeX"
APP_AUTHOR_DOMAIN = "snoopycodex.ph"
APP_DESCRIPTION = "A simple tool to compress images and media inside PowerPoint presentations."
CX_FREEZE_ICON = "assets/icon.ico"

SOCIAL_GITHUB_URL = "https://github.com/SnoopyCodeX"
SOCIAL_FACEBOOK_URL = "https://www.facebook.com/johnroycalimlim"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".svg")
VIDEO_EXTS = (".mp4", ".mov", ".avi", ".wmv", ".mkv", ".m4v", ".webm")
AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".aac", ".wma", ".ogg", ".flac")

# Win11 API constants
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWM_WINDOW_CORNER_PREFERENCE = wintypes.INT
DWMWCP_DEFAULT = 0
DWMWCP_DONOTROUND = 1
DWMWCP_ROUND = 2
DWMWCP_ROUNDSMALL = 3

DARK_CSS = """
    * { color: #e5e7eb; }
    QWidget { background: #0f172a; }
    QLabel { background: transparent; color: #f1f5f9; }

    QFrame#AppBody { background: #1e293b; border-top: 1px solid #334155; }
    QStatusBar#Footer  { 
        background: #0f172a; 
        border-top: 1px solid #334155; 
    }
    QLabel#FooterText { 
        color: #f0f0f0;
        background: none;
        font-size: 9pt; 
    }

    QStatusBar#Footer QProgressBar {
        border: 1px solid #cfcfcf;
        border-radius: 6px;
        background: #f0f0f0;
        color: #0f172a;
        height: 14px;
        text-align: center;
        font-size: 11px;
    }
    QStatusBar#Footer QProgressBar::chunk {
        background-color: #f97316;
        border-radius: 6px;
    }

    TitleBar { background: #1e293b; border-bottom: 1px solid #334155; }
    TitleBar QLabel { color: #f1f5f9; }
    TitleBar QPushButton { background: transparent; border: none; color: #f1f5f9; }
    TitleBar QPushButton:hover { background: #374151; border-radius: 4px; }
    TitleBar QPushButton:pressed { background: #4b5563; }

     /* Close button only */
    TitleBar QPushButton#CloseButton:hover {
        background: #ef4444;
        color: white;
        border-radius: 4px;
    }
    TitleBar QPushButton#CloseButton:pressed {
        background: #dc2626;
    }

    QLineEdit, QTextEdit, QComboBox {
        border: 1px solid #475569; 
        border-radius: 8px; 
        padding: 8px 10px; 
        background: #1e293b; 
        color: #f1f5f9;
        selection-background-color: #3b82f6;
    }
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus { 
        border: 1px solid #3b82f6; 
    }

    QPushButton {
        background: #3b82f6; color: #ffffff; border: none; border-radius: 8px; padding: 10px 14px;
    }
    QPushButton:hover { background: #2563eb; }
    QPushButton:disabled { background: #475569; color: #9ca3af; }

    QPushButton[role="ghost"] { background: transparent; color: #e5e7eb; border: 1px solid #475569; }
    QPushButton[role="ghost"]:hover { background: #1e293b; }

    QPushButton#SocialIcon {
        background: transparent; 
        border: none;
    }

    QFrame#Sidebar { background: #1e293b; border-right: 1px solid #334155; }
    QToolButton[sidebar="true"] {
        background: transparent;
        border: none;
        padding: 12px 14px;
        border-radius: 8px;
        color: #f1f5f9;
        text-align: left;
    }
    QToolButton[sidebar="true"]:hover { background: #374151; }
    QToolButton[sidebar="true"]:checked { background: #1d4ed8; }


    QFrame#StatCard { 
        background: #064e3b; 
        border: 1px solid #10b981; 
        border-radius: 10px; 
        padding: 8px 5px 8px 5px;
    }
"""

LIGHT_CSS = """
    * { 
        color: #111827; 
    }
    QWidget { 
        background: #f8fafc; 
    }
    QLabel { 
        background: transparent; 
        color: #0f172a; 
    }

    QLabel#FilesProcessedLabel {
        color:#6b7280;
    }

    QFrame#AppBody { 
        background: #ffffff; 
        border-top: 1px solid #e5e7eb; 
    }

    QStatusBar#Footer  { 
        background: #f8fafc; 
        border-top: 1px solid #e5e7eb; 
    }
    QLabel#FooterText { 
        color: #6b7280; 
        background: none;
        font-size: 9pt;
    }

    QStatusBar#Footer QProgressBar {
        border: 1px solid #cfcfcf;
        border-radius: 6px;
        background: #f0f0f0;
        height: 14px;
        text-align: center;
        font-size: 11px;
    }
    QStatusBar#Footer QProgressBar::chunk {
        background-color: #f97316;
        border-radius: 6px;
    }

    TitleBar { 
        background: #ffffff; 
        border-bottom: 1px solid #E5E7EB; 
    }
    TitleBar QLabel { 
        color: #0f172a; 
    }
    TitleBar QPushButton {  
        background: transparent;
        border: none; 
    }
    TitleBar QPushButton:hover { 
        background: #F3F4F6;  /* soft hover bg */
        border-radius: 4px; 
    }
    TitleBar QPushButton:pressed { 
        background: #E5E7EB;  /* slightly darker when clicked */ 
    }

     /* Close button only */
    TitleBar  QPushButton#CloseButton:hover {
        background: #EF4444;
        color: white;
        border-radius: 4px;
    }
    TitleBar QPushButton#CloseButton:pressed {
        background: #DC2626; /* deeper red on press */
    }

    QLineEdit, QComboBox {
        border: 1px solid #d1d5db; border-radius: 8px; padding: 8px 10px; background: #ffffff;
        selection-background-color: #2563eb;
    }
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus { 
        border: 1px solid #2563eb; 
    }

    QPushButton {
        background: #2563eb; color: #ffffff; border: none; border-radius: 8px; padding: 10px 14px;
    }
    QPushButton:hover { 
        background: #1d4ed8; 
    }
    QPushButton:disabled { 
        background: #cbd5e1; color: #64748b; 
    }

    QPushButton[role="ghost"] { 
        background: transparent; 
        color: #111827; 
        border: 1px solid #d1d5db; 
    }
    QPushButton[role="ghost"]:hover { 
        background: #f3f4f6; 
    }

    QPushButton#SocialIcon {
        background: transparent; 
        border: none;
    }

    /* Sidebar */
    QFrame#Sidebar { 
        background: #ffffff; 
        border-right: 1px solid #e5e7eb; 
    }

    QToolButton[sidebar="true"] {
        background: transparent; 
        border: none; 
        padding: 12px 14px; 
        border-radius: 8px; 
        color: #0f172a;
        text-align: left;
    }
    QToolButton[sidebar="true"]:hover { 
        background: #f3f4f6; 
    }
    QToolButton[sidebar="true"]:checked { 
        background: #e0e7ff; 
    }

    QFrame#StatCard { 
        background: #ecfdf5; 
        border: 1px solid #a7f3d0; 
        border-radius: 10px; 
        padding: 8px 5px 8px 5px;
    }

    QTextEdit#LogContainer {
        border: 1px solid #d1d5db; 
        border-radius: 8px; 
        padding: 8px 10px; 
        background: #ffffff;
        selection-background-color: #2563eb;
        
        font-family: Consolas, 'Courier New', monospace;
        font-size: 10pt;
        line-height: 1.4em;
        scroll-behavior: smooth;
    }

    /* --- Vertical Scrollbar --- */
    QTextEdit#LogContainer QScrollBar:vertical {
        background: transparent;         /* Hide background */
        width: 8px;
        margin: 0px;
    }
    QTextEdit#LogContainer QScrollBar::handle:vertical {
        background: rgba(71, 85, 105, 0.0);   /* Fully transparent by default */
        border-radius: 4px;
        min-height: 24px;
        transition: background 200ms ease-in-out;
    }
    QTextEdit#LogContainer QScrollBar::handle:vertical:hover,
    QTextEdit#LogContainer QScrollBar::handle:vertical:pressed {
        background: rgba(100, 116, 139, 0.8); /* Visible on hover/drag */
    }

    /* --- Horizontal Scrollbar --- */
    QTextEdit#LogContainer QScrollBar:horizontal {
        background: transparent;
        height: 8px;
        margin: 0px;
    }
    QTextEdit#LogContainer QScrollBar::handle:horizontal {
        background: rgba(71, 85, 105, 0.0);   /* Fully transparent by default */
        border-radius: 4px;
        min-width: 24px;
        transition: background 200ms ease-in-out;
    }
    QTextEdit#LogContainer QScrollBar::handle:horizontal:hover,
    QTextEdit#LogContainer QScrollBar::handle:horizontal:pressed {
        background: rgba(100, 116, 139, 0.8); /* Visible on hover/drag */
    }
"""

__all__ = ['APP_NAME', 'APP_VERSION', 'APP_TITLE', 'APP_AUTHOR', 'APP_AUTHOR_DOMAIN', 'APP_DESCRIPTION', 'SOCIAL_GITHUB_URL', 'SOCIAL_FACEBOOK_URL', 'DARK_CSS', 'LIGHT_CSS']