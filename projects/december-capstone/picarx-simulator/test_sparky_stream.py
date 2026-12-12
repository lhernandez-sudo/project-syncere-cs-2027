import json
import time
import unittest
from urllib.request import urlopen

import numpy as np
from sparky_stream import SparkyStream


class LiveFeedTests(unittest.TestCase):
    def test_latest_frame_replaces_backlog(self):
        stream = SparkyStream('127.0.0.1', 0)
        try:
            for label in ('human', 'stop sign', 'clear'):
                stream.submit(None, (), label, 0.43)
            self.assertEqual(stream.pending.qsize(), 1)
            self.assertEqual(stream.pending.get_nowait()[2], 'clear')
        finally:
            stream.close()

    def test_browser_receives_live_frame_and_vehicle_status(self):
        stream = SparkyStream('127.0.0.1', 0)
        stream.start()
        url = f'http://127.0.0.1:{stream.server.server_port}'
        try:
            for i in range(60):
                stream.state.log(f'Event {i}')
            stream.state.set_context(mode='free', run_seconds_left=12, motor_command_active=False)
            stream.submit(np.zeros((480, 640, 3), dtype=np.uint8), (), 'stop sign', 0.43)
            deadline = time.monotonic() + 3
            while stream.state.snapshot()[2] and time.monotonic() < deadline:
                time.sleep(0.01)
            with urlopen(url + '/frame.jpg', timeout=2) as response:
                self.assertTrue(response.read().startswith(b'\xff\xd8'))
            with urlopen(url + '/status', timeout=2) as response:
                status = json.load(response)
                self.assertEqual(status['scan'], 'stop sign')
                self.assertEqual(status['run_seconds_left'], 12)
                self.assertFalse(status['motor_command_active'])
                self.assertEqual(len(status['events']), 40)
                self.assertIn('Event 59', status['events'][-1])
                self.assertIn('may be driving', status['state'])
            with urlopen(url, timeout=2) as response:
                page = response.read()
                self.assertNotIn(b'Camera test only', page)
                self.assertIn(b'Recent controller log', page)
            stream.state.fail('Camera disconnected')
            self.assertIsNone(stream.state.snapshot()[0])
        finally:
            stream.close()
        self.assertFalse(stream.http.is_alive())
        self.assertFalse(stream.encoder.is_alive())


if __name__ == '__main__':
    unittest.main()
