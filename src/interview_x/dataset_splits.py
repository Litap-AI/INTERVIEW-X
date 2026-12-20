"""Leakage-aware grouped splitting for INTERVIEW-X datasets.

The default grouping unit is question_id. A sidecar CSV can merge related
questions into a shared scenario group when variants or near-duplicate prompts
must remain together.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)


SPLIT_NAMES = ("train", "validation", "test")


class DatasetSplitError(ValueError):
    """Raised when a dataset cannot be safely partitioned."""


def _record_map(records: list[Any], attribute: str, record_name: str) -> dict:
    result = {}
    for record in records:
        record_id = getattr(record, attribute)
        if record_id in result:
            raise DatasetSplitError(f"Duplicate {record_name} ID: {record_id}")
        result[record_id] = record
    return result


def _validate_ratios(ratios: dict[str, float]) -> dict[str, float]:
    if set(ratios) != set(SPLIT_NAMES):
        raise DatasetSplitError(
            "Ratios must contain exactly train, validation, and test."
        )
    clean = {name: float(ratios[name]) for name in SPLIT_NAMES}
    if any(value < 0 for value in clean.values()):
        raise DatasetSplitError("Split ratios cannot be negative.")
    if abs(sum(clean.values()) - 1.0) > 1e-9:
        raise DatasetSplitError("Split ratios must sum to 1.0.")
    if any(value == 0 for value in clean.values()):
        raise DatasetSplitError(
            "All three splits must have a positive requested ratio."
        )
    return clean


def _allocate_counts(size: int, ratios: dict[str, float]) -> dict[str, int]:
    """Largest-remainder allocation, retaining each split when size >= 3."""
    exact = {name: size * ratios[name] for name in SPLIT_NAMES}
    counts = {name: int(exact[name]) for name in SPLIT_NAMES}

    if size >= 3:
        for name in SPLIT_NAMES:
            counts[name] = max(1, counts[name])

    while sum(counts.values()) > size:
        candidates = [name for name in SPLIT_NAMES if counts[name] > 1]
        if not candidates:
            raise DatasetSplitError(
                "Cannot allocate groups while retaining all three splits."
            )
        # Remove from the split most over its ideal allocation.
        chosen = max(
            candidates,
            key=lambda name: (counts[name] - exact[name], counts[name]),
        )
        counts[chosen] -= 1

    while sum(counts.values()) < size:
        chosen = max(
            SPLIT_NAMES,
            key=lambda name: (exact[name] - counts[name], -SPLIT_NAMES.index(name)),
        )
        counts[chosen] += 1

    return counts


def load_group_overrides(path: Path | None) -> dict[str, str]:
    """Load optional question_id -> group_id mappings from a CSV sidecar."""
    if path is None:
        return {}
    if not path.is_file():
        raise DatasetSplitError(f"Group override file does not exist: {path}")

    overrides: dict[str, str] = {}
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required = {"question_id", "group_id"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise DatasetSplitError(
                "Group override CSV requires question_id and group_id columns."
            )
        for row_number, row in enumerate(reader, start=2):
            question_id = (row.get("question_id") or "").strip()
            group_id = (row.get("group_id") or "").strip()
            if not question_id or not group_id:
                raise DatasetSplitError(
                    f"Blank question_id or group_id in override row {row_number}."
                )
            if question_id in overrides:
                raise DatasetSplitError(
                    f"Duplicate question_id in group overrides: {question_id}"
                )
            overrides[question_id] = group_id
    return overrides


def build_group_assignments(
    questions: list[QuestionRecord],
    group_overrides: dict[str, str] | None = None,
    ratios: dict[str, float] | None = None,
    seed: int = 20261220,
) -> tuple[dict[str, str], dict[str, str]]:
    """Return question_id -> split and question_id -> group_id mappings.

    Allocation is stratified by question_format at the scenario-group level.
    All question records sharing a group_id are assigned to the same split.
    """
    group_overrides = group_overrides or {}
    ratios = _validate_ratios(
        ratios or {"train": 0.70, "validation": 0.15, "test": 0.15}
    )

    question_ids = {str(question.question_id) for question in questions}
    unknown_overrides = set(group_overrides) - question_ids
    if unknown_overrides:
        raise DatasetSplitError(
            "Group overrides reference unknown question IDs: "
            + ", ".join(sorted(unknown_overrides))
        )

    group_to_questions: dict[str, list[QuestionRecord]] = defaultdict(list)
    question_to_group: dict[str, str] = {}

    for question in questions:
        question_id = str(question.question_id)
        group_id = group_overrides.get(question_id, question_id)
        question_to_group[question_id] = group_id
        group_to_questions[group_id].append(question)

    strata: dict[str, list[str]] = defaultdict(list)
    for group_id, group_questions in group_to_questions.items():
        formats = sorted({question.question_format for question in group_questions})
        stratum = formats[0] if len(formats) == 1 else "mixed:" + "+".join(formats)
        strata[stratum].append(group_id)

    group_to_split: dict[str, str] = {}

    for stratum, group_ids in sorted(strata.items()):
        ordered = sorted(
            group_ids,
            key=lambda group_id: hashlib.sha256(
                f"{seed}|{stratum}|{group_id}".encode("utf-8")
            ).hexdigest(),
        )
        counts = _allocate_counts(len(ordered), ratios)
        cursor = 0
        for split_name in SPLIT_NAMES:
            next_cursor = cursor + counts[split_name]
            for group_id in ordered[cursor:next_cursor]:
                group_to_split[group_id] = split_name
            cursor = next_cursor

    question_to_split = {
        question_id: group_to_split[group_id]
        for question_id, group_id in question_to_group.items()
    }
    return question_to_split, question_to_group


def _read_jsonl(path: Path, model: type) -> list:
    if not path.is_file():
        raise DatasetSplitError(f"Missing input file: {path}")
    records = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                records.append(model.model_validate_json(line))
            except (ValidationError, ValueError) as exc:
                raise DatasetSplitError(
                    f"Invalid {path.name} record at line {line_number}: {exc}"
                ) from exc
    return records


def _write_jsonl(path: Path, records: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            payload = record.model_dump(mode="json")
            file.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def create_dataset_splits(
    questions_path: Path,
    answers_path: Path,
    evaluations_path: Path,
    output_dir: Path,
    group_overrides_path: Path | None = None,
    ratios: dict[str, float] | None = None,
    seed: int = 20261220,
) -> dict:
    """Validate linked records and write grouped train/validation/test bundles."""
    ratios = _validate_ratios(
        ratios or {"train": 0.70, "validation": 0.15, "test": 0.15}
    )

    questions = _read_jsonl(questions_path, QuestionRecord)
    if not questions:
        raise DatasetSplitError("No question records found; cannot create splits.")
    answers = _read_jsonl(answers_path, AnswerRecord)
    evaluations = _read_jsonl(evaluations_path, AnswerEvaluationRecord)

    question_map = _record_map(questions, "question_id", "question")
    answer_map = _record_map(answers, "answer_id", "answer")
    _record_map(evaluations, "evaluation_id", "evaluation")

    for answer in answers:
        if answer.question_id not in question_map:
            raise DatasetSplitError(
                f"Answer {answer.answer_id} references an unknown question."
            )

    for evaluation in evaluations:
        answer = answer_map.get(evaluation.answer_id)
        if answer is None:
            raise DatasetSplitError(
                f"Evaluation {evaluation.evaluation_id} references an unknown answer."
            )
        validate_evaluation_against_answer(evaluation, answer)

    overrides = load_group_overrides(group_overrides_path)
    question_to_split, question_to_group = build_group_assignments(
        questions, overrides, ratios, seed
    )

    answer_to_split = {
        str(answer.answer_id): question_to_split[str(answer.question_id)]
        for answer in answers
    }
    evaluation_to_split = {
        str(evaluation.evaluation_id): answer_to_split[str(evaluation.answer_id)]
        for evaluation in evaluations
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    split_counts = {}
    label_counts_by_split = {}
    format_counts_by_split = {}
    assignments_path = output_dir / "split_assignments.csv"

    answers_by_split = {
        name: [
            answer
            for answer in answers
            if answer_to_split[str(answer.answer_id)] == name
        ]
        for name in SPLIT_NAMES
    }
    evaluations_by_split = {
        name: [
            evaluation
            for evaluation in evaluations
            if evaluation_to_split[str(evaluation.evaluation_id)] == name
        ]
        for name in SPLIT_NAMES
    }
    questions_by_split = {
        name: [
            question
            for question in questions
            if question_to_split[str(question.question_id)] == name
        ]
        for name in SPLIT_NAMES
    }

    for split_name in SPLIT_NAMES:
        split_dir = output_dir / split_name
        _write_jsonl(split_dir / "questions.jsonl", questions_by_split[split_name])
        _write_jsonl(split_dir / "answers.jsonl", answers_by_split[split_name])
        _write_jsonl(
            split_dir / "evaluations.jsonl",
            evaluations_by_split[split_name],
        )

        split_counts[split_name] = {
            "groups": len(
                {
                    question_to_group[str(question.question_id)]
                    for question in questions_by_split[split_name]
                }
            ),
            "questions": len(questions_by_split[split_name]),
            "answers": len(answers_by_split[split_name]),
            "evaluations": len(evaluations_by_split[split_name]),
        }
        label_counts_by_split[split_name] = dict(
            Counter(
                evaluation.overall_quality_label
                for evaluation in evaluations_by_split[split_name]
            )
        )
        format_counts_by_split[split_name] = dict(
            Counter(
                question.question_format for question in questions_by_split[split_name]
            )
        )

    # Explicitly assert no group or question leakage across partitions.
    group_splits: dict[str, set[str]] = defaultdict(set)
    for question_id, split_name in question_to_split.items():
        group_splits[question_to_group[question_id]].add(split_name)
    leaked_groups = [
        group_id for group_id, values in group_splits.items() if len(values) > 1
    ]
    if leaked_groups:
        raise DatasetSplitError(
            "Scenario groups leaked across splits: " + ", ".join(leaked_groups)
        )

    assignment_rows = []
    for question in sorted(questions, key=lambda item: str(item.question_id)):
        question_id = str(question.question_id)
        related_answers = [
            answer for answer in answers if str(answer.question_id) == question_id
        ]
        related_evaluations = [
            evaluation
            for evaluation in evaluations
            if str(evaluation.question_id) == question_id
        ]
        assignment_rows.append(
            {
                "question_id": question_id,
                "group_id": question_to_group[question_id],
                "split": question_to_split[question_id],
                "question_format": question.question_format,
                "job_family": question.job_family,
                "language": question.language,
                "answer_count": len(related_answers),
                "evaluation_count": len(related_evaluations),
                "quality_labels": "|".join(
                    sorted(
                        {
                            evaluation.overall_quality_label
                            for evaluation in related_evaluations
                        }
                    )
                ),
            }
        )

    with assignments_path.open("w", encoding="utf-8", newline="") as file:
        fieldnames = (
            list(assignment_rows[0])
            if assignment_rows
            else [
                "question_id",
                "group_id",
                "split",
                "question_format",
                "job_family",
                "language",
                "answer_count",
                "evaluation_count",
                "quality_labels",
            ]
        )
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(assignment_rows)

    all_model = bool(evaluations) and all(
        evaluation.evaluation_method == "model"
        and evaluation.review_status == "unreviewed"
        for evaluation in evaluations
    )
    manifest = {
        "dataset_split_version": "0.1.0",
        "split_purpose": "development_diagnostic_only",
        "benchmark_ready": False,
        "label_status": (
            "single_model_silver_unreviewed"
            if all_model
            else "mixed_or_other_review_status"
        ),
        "grouping_policy": (
            "question_id by default; optional group_overrides.csv can merge "
            "related or near-duplicate scenarios"
        ),
        "stratification": "question_format at scenario-group level",
        "seed": seed,
        "requested_ratios": ratios,
        "record_counts": {
            "questions": len(questions),
            "answers": len(answers),
            "evaluations": len(evaluations),
            "groups": len(set(question_to_group.values())),
        },
        "split_counts": split_counts,
        "label_counts_by_split": label_counts_by_split,
        "question_format_counts_by_split": format_counts_by_split,
        "source_sha256": {
            "questions.jsonl": _sha256(questions_path),
            "answers.jsonl": _sha256(answers_path),
            "evaluations.jsonl": _sha256(evaluations_path),
        },
        "files": [
            "split_assignments.csv",
            "train/questions.jsonl",
            "train/answers.jsonl",
            "train/evaluations.jsonl",
            "validation/questions.jsonl",
            "validation/answers.jsonl",
            "validation/evaluations.jsonl",
            "test/questions.jsonl",
            "test/answers.jsonl",
            "test/evaluations.jsonl",
        ],
        "warnings": [
            "A grouped split prevents question/scenario variants from crossing partitions only to the extent that group_overrides.csv correctly identifies related cases.",
            "A split of single-model silver labels is for development diagnostics, not independent benchmark claims.",
            "The current pilot is small and contains limited answer-quality label diversity; do not interpret split metrics as generalisable performance.",
            "Human-reviewed or independently adjudicated reference labels are required for a defensible held-out benchmark.",
        ],
    }
    (output_dir / "split_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest
