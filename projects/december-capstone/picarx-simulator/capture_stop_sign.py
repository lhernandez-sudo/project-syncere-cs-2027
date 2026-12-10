"""Capture 40 sign photos, or install a deliberately cropped reference.

Stop sparky.service first. Capture does not initialize motors or move servos.
No reference is activated until --install-reference and --roi are supplied.
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import time
import json
from handmade_stop_sign import DEFAULT_REFERENCE, HandmadeStopSign


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install-reference', type=Path)
    parser.add_argument('--roi', type=int, nargs=4, metavar=('LEFT', 'TOP', 'RIGHT', 'BOTTOM'))
    parser.add_argument('--output', type=Path, default=Path('/home/louie/picarx-sign-photos'))
    parser.add_argument('--exposure-ev', type=float, default=2)
    args = parser.parse_args()
    if args.roi is not None and args.install_reference is None:
        parser.error('--roi requires --install-reference.')
    import cv2
    if args.install_reference:
        if args.roi is None:
            parser.error('Provide --roi with the pixel bounds of ONLY the sign face.')
        image = cv2.imread(str(args.install_reference))
        if image is None:
            parser.error('Cannot read reference image.')
        left, top, right, bottom = args.roi
        height, width = image.shape[:2]
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            parser.error('ROI must lie within the selected image.')
        crop = image[top:bottom, left:right]
        DEFAULT_REFERENCE.parent.mkdir(parents=True, exist_ok=True)
        temporary = DEFAULT_REFERENCE.with_name('candidate.jpg')
        if not cv2.imwrite(str(temporary), crop):
            raise RuntimeError('Failed to save candidate crop')
        try:
            detector = HandmadeStopSign(temporary)
            temporary.replace(DEFAULT_REFERENCE)
            print(f'Installed {len(detector.points)}-feature reference: {DEFAULT_REFERENCE}')
            print('Restart Sparky: guided and free course both use this reference.')
        finally:
            temporary.unlink(missing_ok=True)
        return
    from picamera2 import Picamera2
    folder = args.output / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    folder.mkdir(parents=True)
    camera = Picamera2()
    thumbnails = []
    try:
        camera.configure(camera.create_video_configuration(main={'size': (640, 480), 'format': 'RGB888'}))
        from camera_lighting import apply_camera_lighting
        lighting = apply_camera_lighting(camera, args.exposure_ev)
        camera.start()
        time.sleep(3)
        metadata = {'lighting': lighting, 'frames': []}
        print('Capturing 40 images over about 20 seconds. Keep the sign face visible.', flush=True)
        print('Vary the sign distance/angle slightly if practical; car remains stopped.', flush=True)
        for index in range(40):
            frame = camera.capture_array('main')
            raw_metadata = camera.capture_metadata()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            metadata['frames'].append({'file': f'sign-{index:02}.jpg',
                'center_mean_gray': float(gray[120:360,160:480].mean()),
                'exposure_us': raw_metadata.get('ExposureTime'),
                'analogue_gain': raw_metadata.get('AnalogueGain')})
            name = f'sign-{index:02}.jpg'
            if not cv2.imwrite(str(folder / name), frame):
                raise RuntimeError(f'Failed to save {name}')
            thumb = cv2.resize(frame, (256, 192))
            cv2.putText(thumb, name, (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            thumbnails.append(thumb)
            print(f'{index+1}/40: {name}', flush=True)
            time.sleep(0.5)
    finally:
        camera.stop()
        camera.close()
    import numpy as np
    sheet = np.vstack([np.hstack(thumbnails[i:i+5]) for i in range(0, 40, 5)])
    if not cv2.imwrite(str(folder / 'contact-sheet.jpg'), sheet):
        raise RuntimeError('Failed to save contact sheet')
    print(f'Photos: {folder}', flush=True)
    (folder / 'capture-metadata.json').write_text(json.dumps(metadata, indent=2))
    print(f'Contact sheet: {folder / "contact-sheet.jpg"}', flush=True)
    print('No reference activated yet: inspect photos and crop ONLY the sign face.', flush=True)


if __name__ == '__main__':
    main()
