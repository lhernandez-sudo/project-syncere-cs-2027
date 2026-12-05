"""Camera preview regressions without a Pi, model download, or camera packages."""

import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.request import urlopen

from camera_detection_preview import PreviewState, capture, handler_for


class PreviewTests(unittest.TestCase):
    def test_failed_or_stale_frame_is_not_served(self):
        state = PreviewState()
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler_for(state))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f'http://127.0.0.1:{server.server_port}/frame.jpg'
        try:
            with self.assertRaises(HTTPError) as error:
                urlopen(url, timeout=2)
            self.assertEqual(error.exception.code, 503)
            state.publish(b'jpeg-test', 'human', 0.2)
            with urlopen(url, timeout=2) as response:
                self.assertEqual(response.read(), b'jpeg-test')
            with state.lock:
                state.updated -= 6
            with self.assertRaises(HTTPError) as error:
                urlopen(url, timeout=2)
            self.assertEqual(error.exception.code, 503)
            state.fail('camera disconnected')
            self.assertIsNone(state.snapshot()[0])
            self.assertEqual(state.snapshot()[2], 'camera disconnected')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_camera_failure_closes_camera_and_invalidates_preview(self):
        scanner = Mock()
        scanner.read_frame.side_effect = RuntimeError('capture failed')
        state = PreviewState()
        state.publish(b'old-image', 'clear', 0.1)
        with patch.dict('sys.modules', {'cv2': Mock()}):
            capture(scanner, state, threading.Event(), 'picamera2', 0)
        scanner.close.assert_called_once()
        self.assertIsNone(state.snapshot()[0])
        self.assertIn('capture failed', state.snapshot()[2])


if __name__ == '__main__':
    unittest.main()
