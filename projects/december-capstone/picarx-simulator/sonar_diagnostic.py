"""Test D2/D3 alone: no Picarx initialization, motors, servos or MCU reset."""
import time
from ultrasonic_reader import UltrasonicReader


def main():
    from robot_hat import Pin, Ultrasonic
    sensor = Ultrasonic(Pin('D2', mode=Pin.OUT),
                        Pin('D3', mode=Pin.IN, pull=Pin.PULL_DOWN))
    reader = None
    try:
        reader = UltrasonicReader(sensor)
        print(f'Trigger BCM={sensor.trig._pin_num}, echo BCM={sensor.echo._pin_num}; '
              f'backend={reader.backend}', flush=True)
        print('Hold a flat target 20–30 cm directly ahead. No car reset or servo commands.', flush=True)
        for _ in range(15):
            distance = reader.read(times=1)
            print(f'distance={distance}cm pulse={reader.last_pulse_us}us '
                  f'echo={reader.last_error or "OK"}', flush=True)
            time.sleep(0.25)
    finally:
        if reader is not None:
            reader.close()
        else:
            sensor.close()


if __name__ == '__main__':
    main()
