"""Check backlog removal, fresh-frame waits, and capture error propagation."""

from queue import Queue
import unittest

from latest_camera_frame import LatestCameraFrame


class Camera:
    def __init__(self):
        self.frames = Queue()
        self.released = False

    def read(self):
        value = self.frames.get(timeout=1)
        return value is not None, value

    def release(self):
        self.released = True


class LatestFrameTests(unittest.TestCase):
    def test_old_frames_are_dropped_and_no_frame_is_reused(self):
        camera = Camera()
        reader = LatestCameraFrame(camera, timeout=0.05)
        try:
            for value in ('old', 'middle', 'new'):
                camera.frames.put(value)
            with reader.condition:
                self.assertTrue(reader.condition.wait_for(lambda: reader.version == 3, timeout=1))
            self.assertEqual(reader.read(), 'new')
            with self.assertRaisesRegex(RuntimeError, 'fresh camera frame'):
                reader.read()
        finally:
            camera.frames.put(None)
            reader.close()
        self.assertTrue(camera.released)

    def test_capture_failure_invalidates_previous_frame(self):
        camera = Camera()
        reader = LatestCameraFrame(camera)
        camera.frames.put('valid')
        self.assertEqual(reader.read(), 'valid')
        camera.frames.put(None)
        with reader.condition:
            self.assertTrue(reader.condition.wait_for(lambda: reader.error is not None, timeout=1))
        with self.assertRaisesRegex(RuntimeError, 'stopped returning'):
            reader.read()
        reader.close()
        self.assertTrue(camera.released)


if __name__ == '__main__':
    unittest.main()
