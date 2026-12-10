import tempfile
from pathlib import Path
import unittest
from unittest.mock import Mock

import cv2
import numpy as np
from handmade_stop_sign import HandmadeStopSign
from camera_scanner import CameraScanner


class ReferenceSignTests(unittest.TestCase):
    def test_missing_reference_is_disabled(self):
        detector = HandmadeStopSign(Path(tempfile.gettempdir()) / 'no-sparky-reference-here.jpg')
        self.assertFalse(detector.enabled)
        self.assertIsNone(detector.detect(None))

    def test_reference_found_in_scene_and_blank_scene_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            rng = np.random.default_rng(42)
            reference = rng.integers(0, 256, (240, 240, 3), dtype=np.uint8)
            cv2.putText(reference, 'STOP', (12, 140), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 5)
            path = Path(directory) / 'reference.jpg'
            cv2.imwrite(str(path), reference)
            detector = HandmadeStopSign(path)
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            frame[100:340, 200:440] = reference
            box = detector.detect(frame)
            self.assertIsNotNone(box)
            self.assertAlmostEqual(box[0], 200/640, delta=0.03)
            self.assertGreaterEqual(detector.last_inliers, 15)
            self.assertIsNone(detector.detect(np.zeros_like(frame)))
            unrelated = rng.integers(0, 256, frame.shape, dtype=np.uint8)
            self.assertIsNone(detector.detect(unrelated))

    def test_custom_detection_reaches_shared_stop_label(self):
        scanner = CameraScanner.__new__(CameraScanner)
        scanner.image_size, scanner.confidence, scanner.classes = 480, 0.45, [0, 1]
        scanner.model = Mock()
        boxes = Mock()
        boxes.cls.tolist.return_value = []
        boxes.conf.tolist.return_value = []
        boxes.xyxyn.tolist.return_value = []
        scanner.model.predict.return_value = [Mock(boxes=boxes)]
        scanner.handmade_sign = Mock(last_score=0.9)
        scanner.handmade_sign.detect.return_value = (0.2, 0.1, 0.5, 0.5)
        scanner.person_until = scanner.sign_until = -1
        scanner.person_hold, scanner.sign_hold, scanner.minimum_sign_area = 0.8, 0.4, 0.005
        detections = scanner.detect_frame(np.zeros((480, 640, 3), dtype=np.uint8))
        self.assertEqual(detections[0].source, 'reference')
        self.assertEqual(scanner.select_label(detections, 10), 'stop sign')


if __name__ == '__main__':
    unittest.main()
