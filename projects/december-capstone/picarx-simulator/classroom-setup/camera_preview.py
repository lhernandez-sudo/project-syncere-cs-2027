"""Start the already-tested Vilib camera stream without commanding any motors."""
import argparse
import time


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flip", action="store_true", help="Flip an upside-down camera image")
    args = parser.parse_args()
    # Import only when running on the Pi; --help also works on a laptop.
    from vilib import Vilib

    try:
        Vilib.camera_start(vflip=args.flip, hflip=False)
        Vilib.display(local=False, web=True)
        print("USB preview: http://10.12.194.1:9000/mjpg", flush=True)
        print("Keep this terminal open. Ctrl+C stops the camera.", flush=True)
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Camera stopped.")
    finally:
        Vilib.camera_close()


if __name__ == "__main__":
    main()
