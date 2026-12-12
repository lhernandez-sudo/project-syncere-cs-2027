import unittest
from voice_commands import match_command, VoiceSession


class FuzzyVoiceCommands(unittest.TestCase):
    def test_small_errors_across_commands(self):
        cases = {
            'sparky free course': 'free',
            'sparkie guided courses': 'guided',
            'sparky start driving': 'guided',
            'sparky look up': 'up',
            'sparky look ahead': 'ahead',
            'sparky what do you see': 'scan',
            'sparky stop': 'stop',
            'a sparky free course': 'free',
            'hey sparkie free courses': 'free',
            'hey sparky guided courses': 'guided',
            'hey sparky start drivin': 'guided',
            'hey sparky look upp': 'up',
            'hey sparky look ahed': 'ahead',
            'hey sparky what do you sees': 'scan',
            'hey sparky stopp': 'stop',
            'stopp': 'stop',
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(match_command(phrase), expected)

    def test_ordinary_and_ambiguous_speech_does_not_start_motion(self):
        for phrase in ('sparky', 'sparky do not start driving', 'someone said sparky free course', 'sparky of course', 'free course', 'guided courses', "he's working free course",
                       "he's forty three course", 'hey alex free course',
                       'hey sparky do not start driving', 'hey sparky never free course',
                       'hey sparky course', 'hey sparky of course',
                       'someone said hey sparky free course'):
            with self.subTest(phrase=phrase):
                self.assertIsNone(match_command(phrase))


class WakeWindowTests(unittest.TestCase):
    def test_wake_pause_then_command_and_short_aliases(self):
        for phrase, expected in [('free course', 'free'), ('free', 'free'),
                                 ('guided', 'guided'), ('look forward', 'ahead'), ('scan', 'scan')]:
            session = VoiceSession()
            self.assertIsNone(session.final('Sparky', 10))
            self.assertTrue(session.woke)
            self.assertEqual(session.final(phrase, 11), expected)
            self.assertIsNone(session.final('free', 12))
            self.assertEqual(match_command('sparky ' + phrase), expected)

    def test_bare_commands_expiry_negation_and_unrelated_speech(self):
        session = VoiceSession()
        self.assertIsNone(session.final('free course', 1))
        session.final('sparky', 10)
        self.assertIsNone(session.final('free course', 14.1))
        session.final('sparky', 20)
        self.assertIsNone(session.final('do not start driving', 21))
        self.assertIsNone(session.final('free course', 22))
        session.final('sparky', 30)
        self.assertIsNone(session.final('someone wants candy', 31))
        self.assertIsNone(session.final('free course', 32))
        self.assertEqual(session.final('stop', 33), 'stop')


if __name__ == '__main__':
    unittest.main()
