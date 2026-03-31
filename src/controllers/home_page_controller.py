import os
from PyQt5 import QtCore

from src.constants import APP_NAME
from src.managers import SettingsManager
from src.managers.log_manager import LogManager
from src.managers.tool_manager import ToolManager
from src.ui.pages import HomePage
from src.utils import flash_taskbar_icon, get_parent_window, human_readable_size, play_notif_sound
from src.managers import CompressionManager

class HomePageController(QtCore.QObject):
    def __init__(self, view: HomePage, settings: SettingsManager, logger: LogManager):
        super().__init__(parent=view)
        self._tool_manager = ToolManager.instance()
        self._compression_manager = CompressionManager(parent=self, tool_manager=self._tool_manager)
        self._view = view
        self._settings = settings
        self._logger = logger

        self._compressed_file_paths = []
        self._old_sizes = []
        self._compression_qualities = ['highest', 'medium', 'low']
        self._selected_quality_index = int(self._settings.get("default_compression_quality_index", 0))
        self._selected_quality_index = max(0, min(len(self._compression_qualities) - 1, self._selected_quality_index))
        self._total_original_size = 0
        self._total_compressed_size = 0
        self._total_files_processed = 0

        self._view.open_file_location_clicked.connect(self._on_open_file_location_clicked)
        self._view.file_removed_from_queue.connect(self._on_remove_file_from_queue)
        self._view.file_dropped.connect(self._on_file_dropped)
        self._view.start_compression.connect(self._on_start_compression_clicked)
        self._view.start_another_compression.connect(self._on_start_another_compression_clicked)
        self._view.compression_quality_changed.connect(self._on_compression_quality_changed)
        self._view.compression_quality_dropdown.setCurrentIndex(self._selected_quality_index)

        # Connect compression manager callbacks
        self._compression_manager.compression_progress.connect(self._view.file_queue_list.update_progress, type=QtCore.Qt.QueuedConnection)
        self._compression_manager.compression_log.connect(self._view.log, type=QtCore.Qt.QueuedConnection)
        self._compression_manager.compression_toast.connect(self._view.show_toast, type=QtCore.Qt.QueuedConnection)
        self._compression_manager.compression_finished.connect(self._on_compression_finished, type=QtCore.Qt.QueuedConnection)
        self._compression_manager.compression_started.connect(self._on_compression_started, type=QtCore.Qt.QueuedConnection)

    def _on_file_dropped(self, path: str):
        base_name = os.path.basename(path)
        file_size = os.path.getsize(path)
        status = 'added' if not self._compression_manager.running else 'waiting'
        
        self._view.file_queue_list.add_file({
            'name': base_name, 
            'size': human_readable_size(file_size), 
            'status': status
        })
        self._compression_manager.addTask(path)

        self._total_original_size += file_size
        self._old_sizes.append(file_size)
        self._updateTotalOriginalSizeLabel()

    def _on_compression_quality_changed(self, index: int):
        self._selected_quality_index = index

    def _on_start_compression_clicked(self):
        # Do nothing if there are no files in the queue or if the queue is already runnning
        if self._compression_manager.running or not self._compression_manager.tasks:
            if not self._compression_manager.tasks:
                self._view.show_toast('No files to process', 'Please add files in the queue to start compressing!', 'error', 5000)
                play_notif_sound('error')
            return

        # Reset total files processed counter and total compressed size
        self._total_files_processed = 0
        self._total_compressed_size = 0
        self._updateTotalCompressedSizeLabel()
        self._updateTotalFilesProcessedLabel()
        
        # Get output path from settings
        output_path = self._settings.get("output_path", "")

        if not output_path:
            # Output path will default to user %USERPROFILE%/Documents/PPTX Compressor
            user_profile = os.path.expanduser('~')
            documents_folder = os.path.join(user_profile, 'Documents')
            output_path = os.path.join(documents_folder, APP_NAME)

        # Create output path if it does not exist
        if not os.path.exists(output_path):
            os.makedirs(output_path)

        # Get selected compression quality
        quality = self._compression_qualities[self._selected_quality_index]

        # Update the status of other files in the queue into 'waiting'
        if 1 < len(self._compression_manager.tasks):
            for i in range(1, len(self._compression_manager.tasks)):
                self._view.file_queue_list.update_status(i, 'waiting')
        
        # Update respective UI elements
        self._view.compress_btn.setText("Compressing...")
        self._view.compress_btn.setVisible(True)
        self._view.compress_btn.setEnabled(False)
        self._view.another_btn.setVisible(False)
        self._view.compression_quality_dropdown.setEnabled(False)
        self._view.total_saved_percent_card.setVisible(False)

        # Clear log container and start compression
        self._view.clear_log()
        self._compression_manager.start(output_path, quality)

    def _on_start_another_compression_clicked(self):
        self._compression_manager.stop()
        self._compressed_file_paths.clear()
        self._compression_manager.tasks.clear()
        self._old_sizes.clear()

        self._total_compressed_size = 0
        self._total_original_size = 0
        self._total_files_processed = 0
        self._updateTotalOriginalSizeLabel()
        self._updateTotalCompressedSizeLabel()
        self._updateTotalFilesProcessedLabel()

        self._view.clear_log()
        self._view.file_queue_list.clear_files()
        self._view.compress_btn.setText("Compress")
        self._view.compress_btn.setVisible(True)
        self._view.compress_btn.setEnabled(True)
        self._view.another_btn.setVisible(False)
        self._view.compression_quality_dropdown.setEnabled(True)
        self._view.total_saved_percent_card.setVisible(False)

    def _on_open_file_location_clicked(self, index):
        compressed_target_file = self._compressed_file_paths[index]
        os.startfile(os.path.dirname(compressed_target_file))

    def _on_remove_file_from_queue(self, index: int):
        file_path = self._compression_manager.tasks[index]['path']
        self._compression_manager.removeTask(index)
        print(f"Removed item at index {index} from the queue: {os.path.basename(file_path)}")

        self._total_original_size -= os.path.getsize(file_path)
        self._updateTotalOriginalSizeLabel()

    def _on_compression_finished(self, index: int, success: bool, output_path: str):
        self._view.file_queue_list.update_status(index, 'failed' if not success else 'done')

        if success:
            old_size = self._old_sizes[index]
            new_size = os.path.getsize(output_path)
            percent_saved = (
                (old_size - new_size)
                / old_size
                * 100
            )

            percent_saved = max(0, min(100, percent_saved))
            percent_saved = round(percent_saved, 2)
            formatted_percent_saved = f"{percent_saved:.2f}%".rstrip("0").rstrip(".")

            self._total_compressed_size += os.path.getsize(output_path)
            self._total_files_processed += 1
            self._compressed_file_paths.append(output_path)
            self._view.file_queue_list.update_status_new_size_label(index, f"{human_readable_size(os.path.getsize(output_path))} ({formatted_percent_saved})")

            self._updateTotalCompressedSizeLabel()
            self._updateTotalFilesProcessedLabel()

            # Optionally delete originals after successful compression.
            # This only affects the input PPTX selected by the user.
            keep_original_files = bool(self._settings.get("keep_original_files", True))
            if not keep_original_files:
                try:
                    input_original_path = self._compression_manager.tasks[index]["path"]
                    if os.path.exists(input_original_path):
                        os.remove(input_original_path)
                except Exception as e:
                    self._logger.warning(f"Failed to delete original file: {e}")

        if self._compression_manager.finished:
            self._updateAndShowStatCard()

            # Update respective UI elements
            self._view.compress_btn.setText("Compress")
            self._view.compress_btn.setVisible(False)
            self._view.compress_btn.setEnabled(False)
            self._view.another_btn.setVisible(True)

            flash_taskbar_icon(get_parent_window(self))

            show_toast_on_complete = bool(self._settings.get("show_toast_on_complete", True))
            play_sound_on_complete = bool(self._settings.get("play_sound_on_complete", True))
            open_output_folder_after_finish = bool(self._settings.get("open_output_folder_after_finish", False))

            total_tasks = len(self._compression_manager.tasks)
            success_count = self._total_files_processed
            all_success = success_count == total_tasks

            if show_toast_on_complete:
                if all_success:
                    self._view.show_toast('Compression Finished', 'All files have been successfully compressed!', 'success', 5000)
                else:
                    failed_count = max(0, total_tasks - success_count)
                    self._view.show_toast('Compression Finished', f'Compression completed with {failed_count} file(s) failed.', 'warn', 6000)

            if play_sound_on_complete:
                if all_success:
                    play_notif_sound('success')
                else:
                    play_notif_sound('warning')

            if open_output_folder_after_finish:
                try:
                    output_dir = self._compression_manager.output_path
                    if output_dir and os.path.exists(output_dir):
                        os.startfile(output_dir)
                except Exception as e:
                    self._logger.warning(f"Failed to open output folder: {e}")

    def _on_compression_started(self, index: int):
        self._view.file_queue_list.update_status(index, "in-progress")

        # If the 'Compress Another' button is visible, it means the user dropped another file after the compression manager finished all its tasks
        if self._view.another_btn.isVisible():
            # Update respective UI elements
            self._view.compress_btn.setText("Compressing...")
            self._view.compress_btn.setVisible(True)
            self._view.compress_btn.setEnabled(False)
            self._view.another_btn.setVisible(False)
            self._view.compression_quality_dropdown.setEnabled(False)
            self._view.total_saved_percent_card.setVisible(False)

            # Clear log container
            self._view.clear_log()

    def _updateTotalOriginalSizeLabel(self):
        self._view.orig_lbl.setText(f"<span style='font-weight: bold;'>Original Size:</span> {human_readable_size(self._total_original_size)}")

    def _updateTotalCompressedSizeLabel(self):
        self._view.new_lbl.setText(f"<span style='font-weight: bold;'>New Size:</span> {human_readable_size(self._total_compressed_size)}")

    def _updateTotalFilesProcessedLabel(self):
        self._view.files_processed_label.setText(f"{self._total_files_processed} file{'s' if self._total_files_processed > 1 or self._total_files_processed == 0 else ''} processed")

    def _updateAndShowStatCard(self, should_show: bool = True):
        percent_saved = (
            (self._total_original_size - self._total_compressed_size)
            / self._total_original_size
            * 100
        )

        percent_saved = max(0, min(100, percent_saved))
        percent_saved = round(percent_saved, 2)
        formatted_percent_saved = f"{percent_saved:.2f}%".rstrip("0").rstrip(".")

        self._view.total_saved_percent_card.setVisible(should_show)
        self._view.saved_lbl.setText(f"{formatted_percent_saved} file size saved")
