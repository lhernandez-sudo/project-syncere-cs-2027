"""Extract a student's decision cell for the real car without changing it."""
import argparse
from pathlib import Path

from run_workbook import check_controller, load_workbook, read_student_source


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path, help="Private .py output, outside the classroom Git repository")
    parser.add_argument("--check", action="store_true", help="Execute trusted student code with fake sensor inputs")
    args = parser.parse_args()
    output = args.output.resolve()
    repository = Path(__file__).resolve().parents[3]
    if output == repository or repository in output.parents:
        parser.error("Keep completed student code outside the classroom repository.")
    if output.suffix != ".py":
        parser.error("Choose a .py output filename.")
    source = read_student_source(args.workbook)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(source)
    print(f"Exported the student cell unchanged: {output}")
    if args.check:
        failures = check_controller(load_workbook(output))
        if failures:
            print("Hardware drive is NOT ready. Failed checks: " + "; ".join(failures))
            raise SystemExit(1)
        print("Behavior checks passed. Preview with real sensors before a supervised drive.")


if __name__ == "__main__":
    main()
