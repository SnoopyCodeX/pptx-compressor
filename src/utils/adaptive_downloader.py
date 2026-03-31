import os
import json
import math
import time
import queue
import threading
from dataclasses import dataclass
from typing import Optional, List

import requests
from PyQt5 import QtCore

@dataclass
class _Chunk:
    start: int
    end: int
    downloaded: int = 0  # bytes downloaded for this chunk
    attempts: int = 0
    in_progress: bool = False
    done: bool = False

class AdaptiveDownloader(QtCore.QObject):
    """
    PyQt5-friendly downloader using `requests` with:
      - Parallel range requests (configurable, auto-adjusting)
      - Resume support via .part file + manifest (.json)
      - Progress (bytes, total, speed B/s, ETA s)
      - Auto-pause on network loss, auto-resume on recovery
      - Non-blocking (runs work off the GUI thread)

    Signals:
      progress(bytes_downloaded: int, total_bytes: int, speed_bps: float, eta_seconds: float)
      status(message: str)
      finished(success: bool, path: str)
      error(message: str)
    """

    progress = QtCore.pyqtSignal(int, int, float, float)
    status = QtCore.pyqtSignal(str)
    finished = QtCore.pyqtSignal(bool, str)
    error = QtCore.pyqtSignal(str)

    def __init__(
        self,
        url: str,
        dest_path: str,
        *,
        tmp_dir: Optional[str] = None,
        chunk_size: int = 2 * 1024 * 1024,  # 2 MiB
        min_workers: int = 2,
        max_workers: int = 8,
        connect_timeout: int = 10,
        read_timeout: int = 30,
        retry_limit: int = 5,
        adjust_interval: float = 5.0,  # seconds between concurrency adjustments
    ):
        super().__init__()
        self.url = url
        self.dest_path = dest_path
        self.tmp_dir = tmp_dir or os.path.dirname(dest_path) or os.getcwd()
        self.chunk_size = max(256 * 1024, int(chunk_size))
        self.min_workers = max(1, int(min_workers))
        self.max_workers = max(self.min_workers, int(max_workers))
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.retry_limit = retry_limit
        self.adjust_interval = adjust_interval

        # Internal state
        self._thread: Optional[QtCore.QThread] = None
        self._stop_flag = threading.Event()
        self._pause_flag = threading.Event()  # true when paused (network down)
        self._workers_should_exit = threading.Event()

        self._support_ranges = False
        self._total_size = 0
        self._manifest_path = self._dest_with_suffix('.json')
        self._part_path = self._dest_with_suffix('.part')
        self._file_lock = threading.Lock()

        self._chunks: List[_Chunk] = []
        self._chunk_q: "queue.Queue[_Chunk]" = queue.Queue()
        self._active_workers = 0
        self._target_workers = self.min_workers

        # speed accounting
        self._bytes_downloaded = 0
        self._speed_window = []  # list[(timestamp, bytes_since_last)]
        self._last_speed_mark = (time.time(), 0)

    # ---------------- Public API ----------------
    def start(self):
        """Start the download in a dedicated QThread (non-blocking)."""
        if self._thread is not None:
            return
        self._thread = QtCore.QThread()
        self.moveToThread(self._thread)
        self._thread.started.connect(self._run)
        self._thread.finished.connect(self._cleanup_thread)
        self._thread.start()

    def stop(self):
        """Request stop (keeps partial data for resume)."""
        self._stop_flag.set()
        self._workers_should_exit.set()

    @staticmethod
    def format_speed(bps):
        units = ["B/s", "KB/s", "MB/s", "GB/s"]
        i = 0

        while bps >= 1024 and i < len(units)-1:
            bps /= 1024
            i += 1
            return f"{bps:.2f} {units[i]}"

    @staticmethod
    def format_eta(seconds):
        if seconds == float("inf"):
            return "∞"

        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)

        if h > 0:
            return f"{h}h {m}m"
        elif m > 0:
            return f"{m}m {s}s"
        else:
            return f"{s}s"

    # ---------------- Internals ----------------
    def _run(self):
        try:
            self.status.emit('Preparing...')
            self._prepare()
            self.status.emit('Downloading...')
            self._download_loop()
        except Exception as e:
            self.error.emit(str(e))
            self.finished.emit(False, self.dest_path)
        finally:
            # Let the thread quit; cleanup via _cleanup_thread
            if self._thread is not None:
                self._thread.quit()

    def _cleanup_thread(self):
        self._thread = None

    def _prepare(self):
        # Probe server for size & range support
        head = requests.head(self.url, allow_redirects=True, timeout=(self.connect_timeout, self.read_timeout))
        head.raise_for_status()

        cl = head.headers.get('Content-Length')
        if not cl:
            # Some servers don't give length in HEAD; try GET with Range: bytes=0-0
            probe = requests.get(self.url, headers={'Range': 'bytes=0-0'}, stream=True,
                                 timeout=(self.connect_timeout, self.read_timeout))
            if probe.status_code in (200, 206):
                cr = probe.headers.get('Content-Range')
                if cr and '/' in cr:
                    self._total_size = int(cr.split('/')[-1])
                    self._support_ranges = True
                else:
                    # fallback: unknown size
                    raise RuntimeError('Server did not provide content length; unsupported for parallel resume.')
            else:
                raise RuntimeError(f'HTTP error probing file: {probe.status_code}')
        else:
            self._total_size = int(cl)
            self._support_ranges = head.headers.get('Accept-Ranges', '').lower() == 'bytes'

        if self._total_size <= 0:
            raise RuntimeError('Invalid or unknown content length.')

        # Ensure tmp dir
        os.makedirs(self.tmp_dir, exist_ok=True)

        # Load or init manifest
        if os.path.exists(self._manifest_path) and os.path.exists(self._part_path):
            self._load_manifest()
        else:
            # fresh manifest
            self._make_fresh_manifest()
            # preallocate .part file
            with open(self._part_path, 'wb') as f:
                f.truncate(self._total_size)
            self._save_manifest()

        # Fill queue with pending chunks
        for ch in self._chunks:
            if not ch.done:
                self._chunk_q.put(ch)

    def _dest_with_suffix(self, suffix: str) -> str:
        base, ext = os.path.splitext(self.dest_path)
        return os.path.join(self.tmp_dir, os.path.basename(base) + suffix)

    def _make_fresh_manifest(self):
        self._chunks.clear()
        if self._support_ranges:
            parts = max(1, math.ceil(self._total_size / self.chunk_size))
            for i in range(parts):
                s = i * self.chunk_size
                e = min(self._total_size - 1, (i + 1) * self.chunk_size - 1)
                self._chunks.append(_Chunk(start=s, end=e))
        else:
            # single chunk fallback
            self._chunks.append(_Chunk(start=0, end=self._total_size - 1))

        self._bytes_downloaded = 0

    def _load_manifest(self):
        try:
            with open(self._manifest_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self._total_size = int(data['total'])
            self._support_ranges = bool(data['ranges'])
            self._bytes_downloaded = int(data.get('downloaded', 0))
            self._chunks = [
                _Chunk(**{
                    'start': int(c['start']),
                    'end': int(c['end']),
                    'downloaded': int(c.get('downloaded', 0)),
                    'attempts': int(c.get('attempts', 0)),
                    'in_progress': False,
                    'done': bool(c.get('done', False)),
                })
                for c in data['chunks']
            ]
        except Exception:
            # If manifest corrupt, start over
            self._make_fresh_manifest()

    def _save_manifest(self):
        tmp_manifest = self._manifest_path + '.tmp'
        data = {
            'url': self.url,
            'dest': self.dest_path,
            'total': self._total_size,
            'ranges': self._support_ranges,
            'downloaded': self._bytes_downloaded,
            'chunks': [
                {
                    'start': c.start,
                    'end': c.end,
                    'downloaded': c.downloaded,
                    'attempts': c.attempts,
                    'done': c.done,
                }
                for c in self._chunks
            ],
        }
        with open(tmp_manifest, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        os.replace(tmp_manifest, self._manifest_path)

    def _download_loop(self):
        # Start worker manager thread(s)
        mgr = threading.Thread(target=self._manager_loop, name='DL-Manager', daemon=True)
        mgr.start()

        # Speed/ETA ticker
        last_adjust = time.time()
        last_bytes = self._bytes_downloaded

        while not self._stop_flag.is_set():
            # Update progress & ETA
            now = time.time()
            delta = now - last_adjust
            if delta >= 0.5:
                bytes_now = self._bytes_downloaded
                speed = (bytes_now - last_bytes) / max(delta, 1e-6)
                remaining = max(0, self._total_size - bytes_now)
                eta = (remaining / speed) if speed > 0 else float('inf')
                self.progress.emit(bytes_now, self._total_size, speed, eta)
                last_bytes = bytes_now

            # Adjust concurrency periodically
            if now - last_adjust >= self.adjust_interval:
                self._auto_adjust_workers()
                last_adjust = now

            # Check done
            if self._all_done():
                self.status.emit('Finalizing...')
                self._finalize_success()
                self.finished.emit(True, self.dest_path)
                return

            time.sleep(0.1)

        # Stopped by request (keep partials)
        self.status.emit('Stopped')
        self._save_manifest()
        self.finished.emit(False, self.dest_path)

    def _manager_loop(self):
        sessions = []
        try:
            while not self._workers_should_exit.is_set():
                # spawn up to target workers
                while self._active_workers < self._target_workers and not self._chunk_q.empty():
                    sess = requests.Session()
                    t = threading.Thread(target=self._worker_proc, args=(sess,), daemon=True)
                    t.start()
                    sessions.append(sess)
                    self._active_workers += 1

                time.sleep(0.1)

                # if no chunks left and no active workers, exit
                if self._chunk_q.empty() and self._active_workers == 0:
                    return
        finally:
            for s in sessions:
                try:
                    s.close()
                except Exception:
                    pass

    def _worker_proc(self, session: requests.Session):
        while not self._workers_should_exit.is_set():
            try:
                ch = self._chunk_q.get_nowait()
            except queue.Empty:
                break

            if ch.done:
                continue

            ch.in_progress = True
            try:
                self._download_chunk(session, ch)
                ch.done = True
            except _NetPause:
                # Network paused; put chunk back and sleep until resumed
                ch.in_progress = False
                self._chunk_q.put(ch)
                # spin until unpaused or stop
                while self._pause_flag.is_set() and not self._workers_should_exit.is_set():
                    time.sleep(0.5)
            except Exception as e:
                ch.in_progress = False
                ch.attempts += 1
                if ch.attempts <= self.retry_limit and not self._workers_should_exit.is_set():
                    # retry later
                    time.sleep(min(2 ** ch.attempts, 10))
                    self._chunk_q.put(ch)
                else:
                    # give up: stop entire download with error
                    self.error.emit(f"Failed chunk {ch.start}-{ch.end}: {e}")
                    self._stop_flag.set()
                    self._workers_should_exit.set()
                    break
            finally:
                self._active_workers = max(0, self._active_workers - 1)

    def _download_chunk(self, session: requests.Session, ch: _Chunk):
        headers = {}
        # Resume inside chunk
        start = ch.start + ch.downloaded
        end = ch.end
        if start > end:
            return
        if self._support_ranges:
            headers['Range'] = f'bytes={start}-{end}'
        # request
        try:
            resp = session.get(
                self.url,
                headers=headers,
                stream=True,
                timeout=(self.connect_timeout, self.read_timeout),
            )
        except requests.RequestException as e:
            # network down? set pause and propagate
            self._set_paused(True, f'Network error: {e}. Pausing...')
            raise _NetPause()

        if resp.status_code not in (200, 206):
            resp.raise_for_status()

        # On resume some servers ignore Range and return 200 with full body; handle carefully
        total_to_write = (end - start + 1)
        written = 0

        with self._file_lock:
            f = open(self._part_path, 'r+b')
        try:
            f.seek(start)
            for chunk in resp.iter_content(chunk_size=64 * 1024):
                if self._workers_should_exit.is_set():
                    break
                if not chunk:
                    continue

                # If network paused mid-stream, trigger pause
                # (requests will usually raise, but guard anyway)
                if self._pause_flag.is_set():
                    raise _NetPause()

                # Write
                f.write(chunk)
                written += len(chunk)
                ch.downloaded += len(chunk)
                # Accounting
                self._bytes_downloaded += len(chunk)

            f.flush()
            os.fsync(f.fileno())
        finally:
            f.close()

        if written < total_to_write:
            # likely connection drop → requeue remaining
            raise _NetPause()

        # If we reached here, chunk completed
        self._save_manifest()

    def _set_paused(self, paused: bool, msg: Optional[str] = None):
        if paused:
            if not self._pause_flag.is_set():
                self._pause_flag.set()
                self.status.emit(msg or 'Paused (network)')
        else:
            if self._pause_flag.is_set():
                self._pause_flag.clear()
                self.status.emit('Resumed')

    def _auto_adjust_workers(self):
        """Simple heuristic to adjust concurrency based on recent speed and errors."""
        # If paused, do nothing
        if self._pause_flag.is_set():
            return
        # If server doesn't support ranges, keep single worker
        if not self._support_ranges:
            self._target_workers = 1
            return
        # Increase gradually while there is backlog
        if not self._chunk_q.empty() and self._target_workers < self.max_workers:
            self._target_workers += 1
        # If near completion or many workers idle, scale down
        if self._chunk_q.qsize() < self._target_workers // 2 and self._target_workers > self.min_workers:
            self._target_workers -= 1

    def _all_done(self) -> bool:
        if self._stop_flag.is_set():
            return False
        for c in self._chunks:
            if not c.done:
                return False
        return True

    def _finalize_success(self):
        # Move part → final and cleanup manifest
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.dest_path) or '.', exist_ok=True)
        os.replace(self._part_path, self.dest_path)
        try:
            os.remove(self._manifest_path)
        except Exception:
            pass

class _NetPause(Exception):
    """Internal control exception to enter paused state or requeue work."""
    pass