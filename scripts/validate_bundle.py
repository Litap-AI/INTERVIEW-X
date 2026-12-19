"""Validate a serialized INTERVIEW-X dataset bundle."""

import json
from pathlib import Path

from interview_x.io.bundle import validate_bundle


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    bundle = root / "data" / "examples" / "interview_x_demo_001"

    report = validate_bundle(bundle, root)
    print("INTERVIEW-X bundle validation passed")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
