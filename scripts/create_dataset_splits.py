"""Create deterministic, question-grouped dataset splits."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from interview_x.dataset_splits import create_dataset_splits


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create leakage-aware INTERVIEW-X train/validation/test splits."
    )
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--evaluations", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--group-overrides", type=Path)
    parser.add_argument("--seed", type=int, default=20261220)
    parser.add_argument("--train-ratio", type=float, default=0.70)
    parser.add_argument("--validation-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    manifest = create_dataset_splits(
        questions_path=args.questions,
        answers_path=args.answers,
        evaluations_path=args.evaluations,
        output_dir=args.output,
        group_overrides_path=args.group_overrides,
        ratios={
            "train": args.train_ratio,
            "validation": args.validation_ratio,
            "test": args.test_ratio,
        },
        seed=args.seed,
    )
    print("INTERVIEW-X grouped split creation passed.")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
