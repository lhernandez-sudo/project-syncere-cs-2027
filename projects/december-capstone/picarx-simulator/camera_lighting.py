"""Shared indoor/backlit camera exposure for capture, preview and both courses."""
import math
import os


def apply_camera_lighting(camera, exposure_ev=None):
    ev = float(os.environ.get('SPARKY_CAMERA_EV', '2') if exposure_ev is None else exposure_ev)
    if not math.isfinite(ev) or not -2 <= ev <= 3:
        raise ValueError('Camera exposure compensation must be -2 to +3 stops.')
    available = camera.camera_controls
    settings = {}
    if 'ExposureValue' in available:
        low, high, _ = available['ExposureValue']
        settings['ExposureValue'] = max(low, min(high, ev))
    if 'AeMeteringMode' in available:
        settings['AeMeteringMode'] = 0  # libcamera CentreWeighted
    if 'AeEnable' in available:
        settings['AeEnable'] = True
    if 'FrameDurationLimits' in available:
        settings['FrameDurationLimits'] = (33333, 100000)  # Allow up to 100 ms exposure.
    if settings:
        camera.set_controls(settings)
    print(f'Camera lighting controls: {settings}', flush=True)
    return settings
