import argparse
import json
import sys
from pathlib import Path

from . import LimitExceeded, Snapshot, loads


def main():
    parser = argparse.ArgumentParser(description="Check all questions in a RIFT case")
    parser.add_argument("case", help="JSON file, or - for stdin")
    parser.add_argument("--explain", action="store_true")
    args = parser.parse_args()
    try:
        text = sys.stdin.read() if args.case == "-" else Path(args.case).read_text("utf-8")
        case = loads(text)
        if not isinstance(case, dict) or not isinstance(case.get("questions"), dict):
            raise ValueError("expected an object with named questions")
        state = Snapshot.create(case["atoms"], case["rules"])
        report = {name: state.ask(expr, explain=args.explain)
                  for name, expr in case["questions"].items()}
        print(json.dumps(report, indent=2))
    except (ValueError, KeyError, OSError, LimitExceeded, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
