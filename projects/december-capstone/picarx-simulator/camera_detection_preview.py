"""Browser preview of OpenCV-annotated YOLO camera scans; no motor commands.

Uses the same person/stop-sign detector and label policy as the hardware runner.
Picamera2 owns the CSI camera. OpenCV draws boxes and encodes browser images.
"""

import argparse
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time

from camera_scanner import CameraScanner


PAGE = b'''<!doctype html><meta name="viewport" content="width=device-width">
<title>PiCar-X camera scan</title>
<style>body{background:#142b45;color:white;font:20px Arial;max-width:900px;margin:30px auto;padding:16px}
img{width:100%;background:#000}pre{white-space:pre-wrap}a{color:#8ee7dc}</style>
<h1>PiCar-X camera scan</h1><p>Camera test only. No motor commands.</p>
<img id="view" alt="Waiting for camera"><pre id="status">Loading detector...</pre>
<p>Boxes: human and stop sign. A clear label means no qualifying detection, not a guarantee of a safe road.</p>
<script>
async function refresh(){
 try{
  const state=await (await fetch('/status',{cache:'no-store'})).json();
  const response=await fetch('/frame.jpg?t='+Date.now(),{cache:'no-store'});
  if(!response.ok)throw new Error(await response.text());
  const url=URL.createObjectURL(await response.blob());
  const view=document.getElementById('view');const old=view.src;view.src=url;
  if(old.startsWith('blob:'))URL.revokeObjectURL(old);
  document.getElementById('status').textContent=JSON.stringify(state,null,2);
 }catch(error){document.getElementById('view').removeAttribute('src');
 document.getElementById('status').textContent='Camera unavailable: '+error.message;}
 setTimeout(refresh,80);
}refresh();</script>'''


class PreviewState:
    """Publish only the latest frame; reject stale or failed camera output."""

    def __init__(self, mode='camera preview only'):
        self.mode = mode
        self.lock = threading.Lock()
        self.jpeg = None
        self.updated = 0.0
        self.status = {"state": "starting"}
        self.context = {}
        self.events = deque(maxlen=40)
        self.error = "Waiting for the first detection."

    def publish(self, jpeg: bytes, label: str, seconds: float) -> None:
        with self.lock:
            self.jpeg = jpeg
            self.updated = time.monotonic()
            self.status = {"scan": label, "inference_seconds": round(seconds, 3),
                           "state": self.mode}
            self.error = ""

    def log(self, message):
        with self.lock:
            self.events.append(time.strftime('%H:%M:%S') + ' ' + str(message)[:300])

    def set_context(self, **values):
        with self.lock:
            self.context = dict(values)

    def fail(self, message: str) -> None:
        with self.lock:
            self.error = message
            self.jpeg = None
            self.events.append(time.strftime('%H:%M:%S') + ' Camera error: ' + str(message)[:300])

    def snapshot(self):
        with self.lock:
            error = self.error
            if not error and time.monotonic() - self.updated > 5:
                error = "No fresh detection for over five seconds."
            return self.jpeg, {**self.status, **self.context, "events": list(self.events)}, error


def annotate_frame(frame, detections, label: str, seconds: float):
    """Draw normalized detector boxes on a BGR copy using OpenCV."""
    import cv2

    image = frame.copy()
    height, width = image.shape[:2]
    for detection in detections:
        left, top, right, bottom = detection.box
        x1, y1 = int(max(0, min(1, left)) * (width - 1)), int(max(0, min(1, top)) * (height - 1))
        x2, y2 = int(max(0, min(1, right)) * (width - 1)), int(max(0, min(1, bottom)) * (height - 1))
        color = (0, 120, 255) if detection.label == "human" else (0, 0, 255)
        cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
        detail = 'custom reference' if detection.source == 'reference' else (
            f'custom model {detection.confidence:.0%}' if detection.source == 'custom model'
            else f'{detection.confidence:.0%}')
        cv2.putText(image, f"{detection.label} {detail}",
                    (x1, max(20, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    cv2.rectangle(image, (0, 0), (width, 34), (20, 20, 20), -1)
    cv2.putText(image, f"scan(): {label} | {seconds:.2f}s", (8, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    return image


def capture(scanner, state: PreviewState, stop: threading.Event, kind: str, index: int,
            stream_url: str | None = None):
    import cv2

    try:
        scanner.open_camera(kind, index, stream_url)
        while not stop.is_set():
            started = time.monotonic()
            frame = scanner.read_frame()
            detections = scanner.detect_frame(frame)
            now = time.monotonic()
            seconds = now - started
            label = scanner.select_label(detections, now)
            image = annotate_frame(frame, detections, label, seconds)
            ok, data = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if not ok:
                raise RuntimeError("OpenCV failed to encode the camera image.")
            state.publish(data.tobytes(), label, seconds)
            print(f"scan() = {label!r}, {seconds:.2f}s", flush=True)
            stop.wait(0.05)
    except Exception as error:
        state.fail(f"{type(error).__name__}: {error}")
        print(f"Camera error: {error}", flush=True)
    finally:
        scanner.close()


def handler_for(state, page=PAGE):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            route = self.path.split('?', 1)[0]
            jpeg, status, error = state.snapshot()
            if route == '/':
                code, mime, data = 200, 'text/html; charset=utf-8', page
            elif route == '/frame.jpg':
                code, mime, data = (503, 'text/plain', error.encode()) if error else (200, 'image/jpeg', jpeg)
            elif route == '/status':
                status['error'] = error
                code, mime, data = 200, 'application/json', json.dumps(status).encode()
            else:
                code, mime, data = 404, 'text/plain', b'Not found'
            self.send_response(code)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera', choices=['picamera2', 'usb', 'stream'], default='picamera2')
    parser.add_argument('--stream-url', default='http://127.0.0.1:9000/mjpg')
    parser.add_argument('--camera-index', type=int, default=0)
    parser.add_argument('--model', default=str(Path(__file__).with_name('yolo11n.pt')))
    parser.add_argument('--confidence', type=float, default=0.45)
    parser.add_argument('--image-size', type=int, default=416,
                        help='Detection resolution; 416 balances speed and signs, 640 helps small signs')
    parser.add_argument('--threads', type=int, default=2, help='CPU inference threads')
    parser.add_argument('--host', default='127.0.0.1', help='Use 0.0.0.0 to allow LAN viewers')
    parser.add_argument('--port', type=int, default=9001)
    args = parser.parse_args()
    if args.threads < 1:
        parser.error('--threads must be positive')
    import torch
    torch.set_num_threads(args.threads)
    scanner = CameraScanner(args.model, confidence=args.confidence, image_size=args.image_size)
    state, stop = PreviewState(), threading.Event()
    server = ThreadingHTTPServer((args.host, args.port), handler_for(state))
    server.daemon_threads = True
    worker = threading.Thread(target=capture, args=(scanner, state, stop, args.camera, args.camera_index, args.stream_url), daemon=True)
    worker.start()
    print(f"Open http://PI-IP-ADDRESS:{args.port}/ (or localhost with SSH forwarding). Ctrl+C stops preview.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()
        worker.join(timeout=5)


if __name__ == '__main__':
    main()
