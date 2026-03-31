from cx_Freeze import setup, Executable

from src.constants import APP_AUTHOR, APP_COPYRIGHT, APP_DESCRIPTION, APP_NAME, APP_VERSION, CX_FREEZE_ICON

# === Build options ===
build_options = {
    "optimize": 2,
    "packages": ["src.ui.components.file_queue"],
    "include_files": [
        ("assets", "assets"),
        ("shared/pptx_compressor.dll", "pptx_compressor.dll")
    ],
    "zip_include_packages": ["*"],
    "zip_exclude_packages": ["qtawesome", "pyqttoast"],
    "include_msvcr": True,
    "build_exe": "cx_freeze_build",
}

executables = [
    Executable(
        "main.py",
        base="Win32GUI",
        shortcut_name= APP_NAME,
        shortcut_dir= r"ProgramMenuFolder",
        target_name=APP_NAME.lower().replace(" ", "_") + ".exe",
        icon=CX_FREEZE_ICON,
        copyright=APP_COPYRIGHT,
    )
]

# === cx_Freeze setup ===
setup(
    name=APP_NAME,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    options={
        "build_exe": build_options
    },
    executables=executables,
    author=APP_AUTHOR,
    maintainer=APP_AUTHOR
)