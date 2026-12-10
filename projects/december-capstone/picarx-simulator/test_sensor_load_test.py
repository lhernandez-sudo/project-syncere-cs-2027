import unittest
from sensor_load_test import classify


class LoadReport(unittest.TestCase):
    def test_incomplete_sequence_does_not_report_pass(self):
        self.assertIn('incomplete', classify([]))
        self.assertIn('incomplete', classify([{'name': 'sonar', 'valid': 15, 'total': 15}]))

    def test_failure_is_assigned_to_observed_phase(self):
        phases = [{'name': name, 'valid': 15, 'total': 15}
                  for name in ('sonar', 'camera', 'steering', 'motor', 'after')]
        self.assertIn('passed', classify(phases))
        phases[3]['valid'] = 0
        result = classify(phases)
        self.assertIn('motor', result)
        self.assertIn('not proof', result)


if __name__ == '__main__':
    unittest.main()
