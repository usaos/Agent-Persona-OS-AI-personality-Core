import time
import threading
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


class DebouncedHandler(FileSystemEventHandler):
    """File change handler with debounce logic"""

    def __init__(self, diff_engine, source_dir: str):
        self.diff_engine = diff_engine
        self.source_dir = source_dir
        self._timer = None
        self._debounce_seconds = 2.0

    def _trigger_diff(self):
        """Trigger diff scan after debounce"""
        try:
            self.diff_engine.scan_and_diff(self.source_dir)
        except Exception:
            pass

    def _schedule(self):
        """Schedule debounced diff scan"""
        if self._timer is not None:
            self._timer.cancel()
        self._timer = threading.Timer(self._debounce_seconds, self._trigger_diff)
        self._timer.daemon = True
        self._timer.start()

    def on_modified(self, event):
        if event.is_directory:
            return
        if event.src_path.endswith(('.txt', '.md')):
            self._schedule()

    def on_created(self, event):
        if event.is_directory:
            return
        if event.src_path.endswith(('.txt', '.md')):
            self._schedule()


def start_watcher(diff_engine, source_dir: str = "./notes"):
    """Start file watcher in background"""
    source_path = Path(source_dir)
    source_path.mkdir(parents=True, exist_ok=True)

    event_handler = DebouncedHandler(diff_engine, source_dir)
    observer = Observer()
    observer.schedule(event_handler, str(source_path), recursive=False)
    observer.start()

    print(f"👀 Watching {source_dir} for changes...")
    print("   Press Ctrl+C to stop")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
