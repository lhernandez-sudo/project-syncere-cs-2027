import unittest
from types import SimpleNamespace
from sign_proximity import SignApproach, validate
from traffic_driver import TrafficRules, Observation


def sign(size):
    return [SimpleNamespace(label='stop sign', box=(0.1, 0.1, 0.1+size, 0.1+size))]


class ApproachTests(unittest.TestCase):
    def test_far_sign_approaches_then_near_sign_stops_for_three_seconds(self):
        approach = SignApproach(0.16)
        rules = TrafficRules()
        near, slow, lost = approach.observe(sign(0.2), 'stop sign', False)
        self.assertEqual((near, slow, lost), (False, True, False))
        self.assertGreater(rules.decide(Observation(False, near, 100, None), 0).speed, 0)
        near, slow, lost = approach.observe(sign(0.5), 'stop sign', False)
        self.assertTrue(near)
        self.assertEqual(rules.decide(Observation(False, near, 100, None), 1).speed, 0)
        self.assertEqual(rules.decide(Observation(False, False, 100, None), 3.9).speed, 0)
        self.assertGreater(rules.decide(Observation(False, False, 100, None), 4).speed, 0)

    def test_lost_sign_does_not_allow_blind_approach(self):
        approach = SignApproach(0.16)
        approach.observe(sign(0.2), 'stop sign', False)
        self.assertTrue(approach.observe([], 'stop sign', False)[2])
        self.assertFalse(approach.observe(sign(0.2), 'stop sign', False)[2])
        self.assertEqual(approach.observe([], 'clear', True), (False, False, False))

    def test_uncalibrated_preserves_existing_stop_and_bad_calibration_rejected(self):
        self.assertTrue(SignApproach().observe(sign(0.2), 'stop sign', False)[0])
        for value in (0, float('nan'), 1):
            with self.assertRaises(ValueError):
                validate({'stop_area': value})


if __name__ == '__main__':
    unittest.main()
