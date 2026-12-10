"""Install our locally trained handmade-sign weights with the car service stopped."""
import argparse
from pathlib import Path
import shutil
from handmade_stop_sign import DEFAULT_MODEL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('weights', type=Path)
    args = parser.parse_args()
    if not args.weights.is_file():
        parser.error('Model file does not exist.')
    from ultralytics import YOLO
    model = YOLO(str(args.weights))
    if set(model.names.values()) != {'handmade stop sign'}:
        parser.error('Expected our one-class handmade stop sign model; refusing installation.')
    DEFAULT_MODEL.parent.mkdir(parents=True, exist_ok=True)
    temporary = DEFAULT_MODEL.with_name('handmade-stop-sign.pending.pt')
    try:
        shutil.copyfile(args.weights, temporary)
        temporary.replace(DEFAULT_MODEL)
    finally:
        temporary.unlink(missing_ok=True)
    print(f'Installed: {DEFAULT_MODEL}')
    print('Restart camera preview first: verify sign-present AND sign-absent scenes.')
    print('Both Sparky courses use this model in addition to the normal person/sign detector.')


if __name__ == '__main__':
    main()
