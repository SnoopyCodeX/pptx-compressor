import os
from PyQt5 import QtCore, QtWidgets

from src.constants import APP_NAME

class SettingsPageController(QtCore.QObject):
    DEFAULT_SETTINGS = {
        "auto_update_enabled": True,
        "check_updates_on_startup": True,
        "include_pre_release_updates": False,
        "play_sound_on_complete": True,
        "show_toast_on_complete": True,
        "default_compression_quality_index": 0,
        "keep_original_files": True,
        "open_output_folder_after_finish": False,
    }

    def __init__(self, view, settings, logger):
        super().__init__(parent=view)
        self._view = view
        self._settings = settings
        self._logger = logger

        self._view.output_btn.clicked.connect(self._on_browse_output_path)
        self._view.save_btn.clicked.connect(self._on_save_clicked)
        self._view.reset_btn.clicked.connect(self._on_reset_defaults_clicked)
        self._load_settings_into_view()

    def _default_output_path(self):
        user_profile = os.path.expanduser('~')
        documents_folder = os.path.join(user_profile, 'Documents')
        return os.path.join(documents_folder, APP_NAME)

    def _load_settings_into_view(self):
        output_path = self._settings.get("output_path", "")
        if not output_path:
            output_path = self._default_output_path()

        self._view.output_edit.setText(output_path)
        self._view.auto_update_checkbox.setChecked(self._settings.get("auto_update_enabled", self.DEFAULT_SETTINGS["auto_update_enabled"]))
        self._view.check_updates_on_startup_checkbox.setChecked(self._settings.get("check_updates_on_startup", self.DEFAULT_SETTINGS["check_updates_on_startup"]))
        self._view.include_pre_release_updates_checkbox.setChecked(self._settings.get("include_pre_release_updates", self.DEFAULT_SETTINGS["include_pre_release_updates"]))
        self._view.play_sound_on_complete_checkbox.setChecked(self._settings.get("play_sound_on_complete", self.DEFAULT_SETTINGS["play_sound_on_complete"]))
        self._view.show_toast_on_complete_checkbox.setChecked(self._settings.get("show_toast_on_complete", self.DEFAULT_SETTINGS["show_toast_on_complete"]))
        quality_index = int(self._settings.get("default_compression_quality_index", self.DEFAULT_SETTINGS["default_compression_quality_index"]))
        quality_index = max(0, min(self._view.default_quality_combo.count() - 1, quality_index))
        self._view.default_quality_combo.setCurrentIndex(quality_index)
        self._view.keep_original_files_checkbox.setChecked(self._settings.get("keep_original_files", self.DEFAULT_SETTINGS["keep_original_files"]))
        self._view.open_output_folder_after_finish_checkbox.setChecked(self._settings.get("open_output_folder_after_finish", self.DEFAULT_SETTINGS["open_output_folder_after_finish"]))

    def _set_feedback(self, text: str, is_error: bool = False):
        color = "#b00020" if is_error else "#2f7d32"
        self._view.settings_feedback_label.setStyleSheet(f"color: {color};")
        self._view.settings_feedback_label.setText(text)

    def _on_browse_output_path(self):
        current_path = self._view.output_edit.text().strip() or self._default_output_path()
        selected_dir = QtWidgets.QFileDialog.getExistingDirectory(
            self._view,
            "Choose Output Folder",
            current_path
        )
        if selected_dir:
            self._view.output_edit.setText(selected_dir)

    def _on_save_clicked(self):
        output_path = self._view.output_edit.text().strip() or self._default_output_path()
        output_path = os.path.normpath(output_path)

        try:
            os.makedirs(output_path, exist_ok=True)
        except OSError:
            self._set_feedback("Unable to create output folder. Please choose another path.", is_error=True)
            self._logger.error(f"Failed to create output path: {output_path}")
            return

        self._settings.set("output_path", output_path)
        self._settings.set("auto_update_enabled", self._view.auto_update_checkbox.isChecked())
        self._settings.set("check_updates_on_startup", self._view.check_updates_on_startup_checkbox.isChecked())
        self._settings.set("include_pre_release_updates", self._view.include_pre_release_updates_checkbox.isChecked())
        self._settings.set("play_sound_on_complete", self._view.play_sound_on_complete_checkbox.isChecked())
        self._settings.set("show_toast_on_complete", self._view.show_toast_on_complete_checkbox.isChecked())
        self._settings.set("default_compression_quality_index", self._view.default_quality_combo.currentIndex())
        self._settings.set("keep_original_files", self._view.keep_original_files_checkbox.isChecked())
        self._settings.set("open_output_folder_after_finish", self._view.open_output_folder_after_finish_checkbox.isChecked())

        self._set_feedback("Settings saved.")
        self._logger.info("Application settings were updated.")

    def _on_reset_defaults_clicked(self):
        self._view.output_edit.setText(self._default_output_path())
        self._view.auto_update_checkbox.setChecked(self.DEFAULT_SETTINGS["auto_update_enabled"])
        self._view.check_updates_on_startup_checkbox.setChecked(self.DEFAULT_SETTINGS["check_updates_on_startup"])
        self._view.include_pre_release_updates_checkbox.setChecked(self.DEFAULT_SETTINGS["include_pre_release_updates"])
        self._view.play_sound_on_complete_checkbox.setChecked(self.DEFAULT_SETTINGS["play_sound_on_complete"])
        self._view.show_toast_on_complete_checkbox.setChecked(self.DEFAULT_SETTINGS["show_toast_on_complete"])
        self._view.default_quality_combo.setCurrentIndex(self.DEFAULT_SETTINGS["default_compression_quality_index"])
        self._view.keep_original_files_checkbox.setChecked(self.DEFAULT_SETTINGS["keep_original_files"])
        self._view.open_output_folder_after_finish_checkbox.setChecked(self.DEFAULT_SETTINGS["open_output_folder_after_finish"])
        self._set_feedback("Defaults restored. Click Save Settings to apply.")