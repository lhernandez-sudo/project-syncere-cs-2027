"""Drain a video stream continuously, retaining only its newest decoded frame."""

import threading
import time


class LatestCameraFrame:
    """One reader owns VideoCapture; inference never processes a frame queue."""

    def __init__(self, camera, *, timeout: float = 2.0):
        self.camera = camera
        self.timeout = timeout
        self.condition = threading.Condition()
        self.stop = threading.Event()
        self.frame = None
        self.received_at = 0.0
        self.version = 0
        self.consumed = 0
        self.error = None
        self.worker = threading.Thread(target=self._read, daemon=True)
        self.worker.start()

    def _read(self):
        try:
            while not self.stop.is_set():
                ok, frame = self.camera.read()
                if not ok or frame is None:
                    raise RuntimeError("Camera stream stopped returning frames.")
                with self.condition:
                    self.frame = frame
                    self.received_at = time.monotonic()
                    self.version += 1
                    self.condition.notify_all()
        except Exception as error:
            with self.condition:
                self.error = str(error)
                self.frame = None
                self.condition.notify_all()
        finally:
            self.camera.release()

    def read(self):
        with self.condition:
            ready = self.condition.wait_for(
                lambda: self.error is not None or self.stop.is_set()
                or self.version > self.consumed, timeout=self.timeout,
            )
            if self.error:
                raise RuntimeError(self.error)
            if self.stop.is_set():
                raise RuntimeError("Camera stream is closed.")
            if not ready or self.frame is None or time.monotonic() - self.received_at > self.timeout:
                raise RuntimeError("Timed out waiting for a fresh camera frame.")
            self.consumed = self.version
            return self.frame

    def close(self):
        self.stop.set()
        with self.condition:
            self.condition.notify_all()
        # The OpenCV stream has a read timeout. Only its reader releases it,
        # avoiding a release/read race during shutdown.
        self.worker.join(timeout=self.timeout + 1)
