"""Small simulation review examples. No camera or motors are initialized."""


def choose_message(distance_cm: float) -> str:
    """Return a word for this example; returning text does not move a car."""
    if distance_cm < 25:
        return "stop"
    return "go"


def main() -> None:
    print("INPUTS")
    camera_word = "human"
    distance_cm = 80.0
    print(camera_word)
    print(distance_cm)

    print("CONDITIONS")
    distance_cm = 24
    if distance_cm < 25:
        print("too close")
    else:
        print("distance allows")

    print("FUNCTION")
    print(choose_message(18))
    print(choose_message(25))

    print("FOR LOOP")
    readings = [80, 24, 25]
    for reading in readings:
        print(reading)

    print("WHILE LOOP")
    checks_left = 3
    while checks_left > 0:
        print(checks_left)
        checks_left = checks_left - 1


if __name__ == "__main__":
    main()
