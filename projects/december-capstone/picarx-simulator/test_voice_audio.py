import struct
import unittest
from voice_audio import amplify_pcm16


class MicrophoneGain(unittest.TestCase):
    def test_soft_audio_is_amplified_and_polarity_preserved(self):
        result, level = amplify_pcm16(struct.pack('<4h', 100, -100, 200, -200), 3)
        self.assertEqual(struct.unpack('<4h', result), (300, -300, 600, -600))
        self.assertEqual(level['clipped_percent'], 0)

    def test_loud_audio_saturates_without_wrapping(self):
        result, level = amplify_pcm16(struct.pack('<2h', 20000, -20000), 3)
        self.assertEqual(struct.unpack('<2h', result), (32767, -32768))
        self.assertEqual(level['clipped_percent'], 100)

    def test_silence_and_bad_inputs(self):
        result, level = amplify_pcm16(bytes(20), 3)
        self.assertEqual(result, bytes(20))
        self.assertEqual(level['clipped_percent'], 0)
        for gain in (0, 9, float('nan')):
            with self.assertRaises(ValueError):
                amplify_pcm16(bytes(2), gain)
        with self.assertRaises(ValueError):
            amplify_pcm16(bytes(1), 3)


if __name__ == '__main__':
    unittest.main()
