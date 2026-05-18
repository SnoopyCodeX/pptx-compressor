from PyQt5 import QtWidgets, QtGui, QtCore

from src.constants import (
    APP_AUTHOR,
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
    SOCIAL_FACEBOOK_URL,
    SOCIAL_GITHUB_URL,
)

class AboutPage(QtWidgets.QWidget):
    def __init__(self, app_icon_path: str = None, parent=None):
        super().__init__(parent)
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(12)

        title = QtWidgets.QLabel("About")
        f = title.font(); f.setPointSize(12); f.setBold(True); title.setFont(f)
        lay.addWidget(title)

        top = QtWidgets.QHBoxLayout()
        icon_lbl = QtWidgets.QLabel()
        icon_lbl.setFixedSize(64, 64)
        if app_icon_path and QtCore.QFile.exists(app_icon_path):
            icon_lbl.setPixmap(QtGui.QPixmap(app_icon_path).scaled(64, 64, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        name = QtWidgets.QLabel(f"<b>{APP_NAME}</b><br/>Version {APP_VERSION}<br/>{APP_DESCRIPTION}")
        name.setWordWrap(True)
        top.addWidget(icon_lbl)
        top.addWidget(name, 1)
        lay.addLayout(top)

        what_group = QtWidgets.QGroupBox("What this app does")
        what_layout = QtWidgets.QVBoxLayout(what_group)
        what_text = QtWidgets.QLabel(
            "PPTX Compressor reduces PowerPoint file size by compressing images, videos, and audio directly in your files.\n"
            "All processing runs locally on your machine without affecting your layouts and animations."
        )
        what_text.setWordWrap(True)
        what_layout.addWidget(what_text)
        lay.addWidget(what_group)

        dev_group = QtWidgets.QGroupBox("Developer")
        dev_layout = QtWidgets.QFormLayout(dev_group)
        dev_layout.setFieldGrowthPolicy(QtWidgets.QFormLayout.ExpandingFieldsGrow)
        author_val = QtWidgets.QLabel(APP_AUTHOR)
        author_val.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        version_val = QtWidgets.QLabel(APP_VERSION)
        version_val.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        dev_layout.addRow("Author:", author_val)
        dev_layout.addRow("Current version:", version_val)
        lay.addWidget(dev_group)

        links_group = QtWidgets.QGroupBox("Social Links")
        links_layout = QtWidgets.QVBoxLayout(links_group)
        github_link = QtWidgets.QLabel(f'<a href="{SOCIAL_GITHUB_URL}">GitHub</a>')
        github_link.setOpenExternalLinks(True)
        github_link.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
        facebook_link = QtWidgets.QLabel(f'<a href="{SOCIAL_FACEBOOK_URL}">Facebook</a>')
        facebook_link.setOpenExternalLinks(True)
        facebook_link.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
        links_layout.addWidget(github_link)
        links_layout.addWidget(facebook_link)
        lay.addWidget(links_group)

        support_note = QtWidgets.QLabel(
            "Need help or found an issue? Reach out to our <a href='https://pptx-compressor.vercel.app/feedback'>forum</a>."
        )
        support_note.setWordWrap(True)
        lay.addWidget(support_note)
        lay.addStretch(1)