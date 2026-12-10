"""Display live recognition without initializing the car or camera.

Stop sparky.service first. Recognized words appear in this terminal; no audio
or transcript files are created. Say one command, then pause for two seconds.
"""
import argparse
from pathlib import Path
import queue
import threading
from sparky import VoiceInput


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path,
                        default=Path('/home/louie/.local/share/sparky/vosk-model-small-en-us-0.15'))
    parser.add_argument('--device', default='plughw:CARD=Device,DEV=0')
    parser.add_argument('--gain', type=float, default=3)
    args = parser.parse_args()
    if not args.model.is_dir():
        parser.error('Voice model not found; pass its path with --model.')
    if not 1 <= args.gain <= 8:
        parser.error('Gain must be 1–8.')
    events, halted, shutdown = queue.Queue(), threading.Event(), threading.Event()
    voice = VoiceInput(args.model, args.device, events, halted, shutdown,
                       gain=args.gain, debug=True)
    print('SPEECH ONLY: no car/camera initialization. Ctrl+C exits.', flush=True)
    print('Say: Hey Sparky, what do you see? Then pause for two seconds.', flush=True)
    voice.start()
    try:
        while voice.is_alive() or not events.empty():
            try:
                event = events.get(timeout=0.2)
            except queue.Empty:
                continue
            if isinstance(event, tuple):
                raise RuntimeError(event[1])
            if event == 'ready':
                print('LISTENING NOW', flush=True)
            else:
                print(f'Recognized command: {event} (diagnostic only; no action)', flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        shutdown.set()
        voice.join(timeout=4)


if __name__ == '__main__':
    main()
