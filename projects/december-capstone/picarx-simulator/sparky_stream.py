"""Read-only browser feed using Sparky's existing camera and detections.

Encoding runs separately; slow viewers cannot queue camera work or motor work.
"""
from http.server import ThreadingHTTPServer
import queue
import threading

from camera_detection_preview import PAGE, PreviewState, annotate_frame, handler_for


class SparkyStream:
    def __init__(self, host='0.0.0.0', port=9001):
        self.state = PreviewState("Sparky live camera; vehicle may be driving")
        self.pending = queue.Queue(maxsize=1)
        self.stopped = threading.Event()
        page = PAGE.replace(b'Camera test only. No motor commands.',
                            b'Sparky live feed. The car may be driving. Viewer has no controls.')
        self.server = ThreadingHTTPServer((host, port), handler_for(self.state, page))
        self.server.daemon_threads = True
        self.http = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.encoder = threading.Thread(target=self.encode, daemon=True)

    def start(self):
        self.http.start()
        self.encoder.start()

    def submit(self, frame, detections, label, seconds):
        # Camera frames are not modified after publication. Retain one reference.
        try:
            self.pending.get_nowait()
        except queue.Empty:
            pass
        try:
            self.pending.put_nowait((frame, detections, label, seconds))
        except queue.Full:
            pass

    def encode(self):
        import cv2
        while not self.stopped.is_set():
            try:
                frame, detections, label, seconds = self.pending.get(timeout=0.2)
            except queue.Empty:
                continue
            try:
                image = annotate_frame(frame, detections, label, seconds)
                ok, jpeg = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 75])
                if not ok:
                    raise RuntimeError('JPEG encoding failed')
                self.state.publish(jpeg.tobytes(), label, seconds)
            except Exception as error:
                self.state.fail(f'Livestream: {error}')

    def close(self):
        self.stopped.set()
        if self.http.is_alive():
            self.server.shutdown()
            self.http.join(timeout=2)
        self.server.server_close()
        if self.encoder.is_alive():
            self.encoder.join(timeout=2)
