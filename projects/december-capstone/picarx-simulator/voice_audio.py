"""PCM16 microphone gain and level measurements; no recordings retained."""
from array import array
import math
import sys


def amplify_pcm16(data: bytes, gain: float):
    if len(data) % 2:
        raise ValueError('PCM16 requires complete two-byte samples')
    if not math.isfinite(gain) or not 1 <= gain <= 8:
        raise ValueError('Microphone gain must be between 1 and 8')
    samples = array('h')
    samples.frombytes(data)
    if sys.byteorder != 'little':
        samples.byteswap()
    rms = math.sqrt(sum(int(x) ** 2 for x in samples) / len(samples)) if samples else 0
    clipped = 0
    for index, value in enumerate(samples):
        boosted = round(value * gain)
        clipped += int(boosted < -32768 or boosted > 32767)
        samples[index] = max(-32768, min(32767, boosted))
    if sys.byteorder != 'little':
        samples.byteswap()
    return samples.tobytes(), {
        'raw_rms_dbfs': round(20 * math.log10(max(rms, 1) / 32768), 1),
        'clipped_percent': round(100 * clipped / max(1, len(samples)), 1),
    }
