"""
Animated spinner shown while the model is thinking.
Automatically disabled when stdout is not a TTY (pipes, tests).
"""
import sys
import threading

from utils.colors import colorize


class Spinner:
    FRAMES = '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'

    def __init__(self, text='', color='stat', enabled=None):
        self.text = text
        self.color = color
        self.enabled = sys.stdout.isatty() if enabled is None else enabled
        self._stop_event = threading.Event()
        self._thread = None

    def start(self):
        """Start the animation (no-op when disabled or already running)"""
        if not self.enabled or self._thread is not None:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        i = 0
        while not self._stop_event.is_set():
            frame = self.FRAMES[i % len(self.FRAMES)]
            sys.stdout.write('\r' + colorize(f"{frame} {self.text}", self.color))
            sys.stdout.flush()
            i += 1
            self._stop_event.wait(0.08)

    def stop(self):
        """Stop the animation and clear the line (idempotent)"""
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread.join(timeout=1)
        self._thread = None
        sys.stdout.write('\r' + ' ' * (len(self.text) + 4) + '\r')
        sys.stdout.flush()
