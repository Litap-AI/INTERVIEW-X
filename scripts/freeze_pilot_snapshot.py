"""Freeze a validated INTERVIEW-X pilot and its diagnostic splits."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)
from interview_x.schemas.rubric import validate_evaluation_against_rubric
from interview_x.taxonomy.rubric_loader import load_answer_rubric


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path, model: type) -> list:
    if not path.is_file():
        raise FileNotFoundError(f"Missing required file: {path}")
    records = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if line.strip():
                try:
                    records.append(model.model_validate_json(line))
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid record in {path} line {line_number}: {exc}"
                    ) from exc
    return records


def ensure_unique(records: list, attribute: str, name: str) -> dict:
    mapping = {}
    for record in records:
        key = str(getattr(record, attribute))
        if key in mapping:
            raise ValueError(f"Duplicate {name} ID: {key}")
        mapping[key] = record
    return mapping


def read_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_pilot(pilot_dir: Path, split_dir: Path, repository_root: Path) -> dict:
    pilot_manifest = read_manifest(pilot_dir / "manifest.json")
    split_manifest = read_manifest(split_dir / "split_manifest.json")

    questions = read_jsonl(pilot_dir / "questions.jsonl", QuestionRecord)
    answers = read_jsonl(pilot_dir / "answers.jsonl", AnswerRecord)

    evaluation_path = (
        pilot_dir
        / "ai_evaluations"
        / "CONSOLIDATED-MODEL-SILVER-001"
        / "ai_evaluations_model_silver_40.jsonl"
    )
    evaluations = read_jsonl(evaluation_path, AnswerEvaluationRecord)

    qmap = ensure_unique(questions, "question_id", "question")
    amap = ensure_unique(answers, "answer_id", "answer")
    ensure_unique(evaluations, "evaluation_id", "evaluation")

    if len(questions) != 40 or len(answers) != 40 or len(evaluations) != 40:
        raise ValueError("Expected exactly 40 questions, answers, and evaluations.")

    expected_hashes = split_manifest["source_sha256"]
    source_paths = {
        "questions.jsonl": pilot_dir / "questions.jsonl",
        "answers.jsonl": pilot_dir / "answers.jsonl",
        "evaluations.jsonl": evaluation_path,
    }
    actual_hashes = {name: sha256(path) for name, path in source_paths.items()}
    if actual_hashes != expected_hashes:
        raise ValueError(
            "Pilot source checksums do not match the validated split manifest."
        )

    rubric = load_answer_rubric(repository_root)
    for answer in answers:
        if str(answer.question_id) not in qmap:
            raise ValueError(f"Answer references unknown question: {answer.answer_id}")

    for evaluation in evaluations:
        answer = amap.get(str(evaluation.answer_id))
        if answer is None:
            raise ValueError(
                f"Evaluation references unknown answer: {evaluation.evaluation_id}"
            )
        validate_evaluation_against_answer(evaluation, answer)
        validate_evaluation_against_rubric(evaluation, rubric)
        if (
            evaluation.evaluation_method != "model"
            or evaluation.evaluator_model_id != "openai:gpt-6"
            or evaluation.review_status != "unreviewed"
        ):
            raise ValueError("Expected unreviewed openai:gpt-6 model silver labels.")

    expected_splits = {"train": 30, "validation": 5, "test": 5}
    actual_split_ids: dict[str, set[str]] = {}
    for split_name, expected_count in expected_splits.items():
        split_folder = split_dir / split_name
        split_questions = read_jsonl(split_folder / "questions.jsonl", QuestionRecord)
        split_answers = read_jsonl(split_folder / "answers.jsonl", AnswerRecord)
        split_evaluations = read_jsonl(
            split_folder / "evaluations.jsonl", AnswerEvaluationRecord
        )
        if not (
            len(split_questions)
            == len(split_answers)
            == len(split_evaluations)
            == expected_count
        ):
            raise ValueError(f"Unexpected split count in {split_name}.")
        actual_split_ids[split_name] = {
            str(question.question_id) for question in split_questions
        }

    if any(
        actual_split_ids[a] & actual_split_ids[b]
        for a, b in (("train", "validation"), ("train", "test"), ("validation", "test"))
    ):
        raise ValueError("Question IDs overlap across splits.")

    all_split_ids = set().union(*actual_split_ids.values())
    if all_split_ids != set(qmap):
        raise ValueError("Split questions do not exactly cover the pilot questions.")

    return {
        "pilot_manifest": pilot_manifest,
        "split_manifest": split_manifest,
        "source_hashes": actual_hashes,
        "record_counts": {
            "questions": len(questions),
            "answers": len(answers),
            "evaluations": len(evaluations),
        },
        "split_counts": expected_splits,
        "status": "verified_for_freeze",
    }


def freeze_snapshot(
    pilot_dir: Path,
    split_dir: Path,
    output_dir: Path,
    repository_root: Path,
) -> Path:
    if output_dir.exists():
        raise FileExistsError(
            f"Snapshot output already exists: {output_dir}. "
            "Choose a new versioned output directory; do not overwrite a freeze."
        )

    verification = verify_pilot(pilot_dir, split_dir, repository_root)

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = output_dir.with_name(output_dir.name + ".staging")
    if staging.exists():
        shutil.rmtree(staging)

    staging.mkdir(parents=True)
    shutil.copytree(pilot_dir, staging / "pilot")
    shutil.copytree(split_dir, staging / "splits")

    inventory = {}
    for path in sorted(staging.rglob("*")):
        if path.is_file():
            inventory[str(path.relative_to(staging))] = {
                "size_bytes": path.stat().st_size,
                "sha256": sha256(path),
            }

    freeze_manifest = {
        "snapshot_id": "INTERVIEW-X-HA-001-v0.1.0",
        "snapshot_status": "frozen_development_snapshot",
        "frozen_at_utc": datetime.now(UTC).isoformat(),
        "verification": verification,
        "files": inventory,
        "interpretation": {
            "evaluation_labels": "single_model_silver_unreviewed",
            "benchmark_ready": False,
            "human_validated": False,
            "psychometric_validity_claim": False,
            "permitted_use": "development, pipeline testing, and diagnostic split testing",
        },
        "immutability_rule": (
            "Do not edit files in this snapshot. Any change requires a new "
            "versioned snapshot and a new manifest."
        ),
    }
    (staging / "FREEZE_MANIFEST.json").write_text(
        json.dumps(freeze_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    staging.rename(output_dir)

    archive_path = output_dir.parent / f"{output_dir.name}.zip"
    with zipfile.ZipFile(
        archive_path, "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        for path in sorted(output_dir.rglob("*")):
            if path.is_file():
                archive.write(path, arcname=str(path.relative_to(output_dir.parent)))

    print("INTERVIEW-X pilot snapshot frozen.")
    print(f"Snapshot directory: {output_dir}")
    print(f"Snapshot archive: {archive_path}")
    print(json.dumps(verification["record_counts"], indent=2))
    print(json.dumps(verification["split_counts"], indent=2))
    print(f"Files checksummed: {len(inventory)}")
    return archive_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pilot",
        type=Path,
        default=Path("data/pilot/INTERVIEW-X-HA-001"),
    )
    parser.add_argument(
        "--splits",
        type=Path,
        default=Path("data/processed/splits/INTERVIEW-X-HA-001"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/frozen/INTERVIEW-X-HA-001-v0.1.0"),
    )
    parser.add_argument(
        "--repository-root",
        type=Path,
        default=Path.cwd(),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    freeze_snapshot(
        pilot_dir=args.pilot,
        split_dir=args.splits,
        output_dir=args.output,
        repository_root=args.repository_root,
    )


if __name__ == "__main__":
    main()
