import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from camera_lighting import apply_camera_lighting


class LightingTests(unittest.TestCase):
    def test_brighten_without_fixed_manual_gain(self):
        camera = SimpleNamespace(camera_controls={'ExposureValue': (-8, 8, 0),
            'AeEnable': (), 'AeMeteringMode': (), 'FrameDurationLimits': ()}, set_controls=Mock())
        settings = apply_camera_lighting(camera, 2)
        self.assertEqual(settings['ExposureValue'], 2)
        self.assertTrue(settings['AeEnable'])
        self.assertEqual(settings['FrameDurationLimits'], (33333, 100000))
        self.assertNotIn('AnalogueGain', settings)

    def test_unsupported_controls_are_skipped_and_bad_ev_rejected(self):
        camera = SimpleNamespace(camera_controls={}, set_controls=Mock())
        self.assertEqual(apply_camera_lighting(camera, 0), {})
        camera.set_controls.assert_not_called()
        with self.assertRaises(ValueError):
            apply_camera_lighting(camera, float('nan'))


if __name__ == '__main__':
    unittest.main()
