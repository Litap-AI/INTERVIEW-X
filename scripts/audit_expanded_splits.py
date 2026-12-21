"""Independently audit the expanded INTERVIEW-X dataset splits."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)

SPLITS = ("train", "validation", "test")

EXPECTED_COUNTS = {
    "train": {"groups": 30, "questions": 30, "answers": 120, "evaluations": 120},
    "validation": {
        "groups": 5,
        "questions": 5,
        "answers": 20,
        "evaluations": 20,
    },
    "test": {"groups": 5, "questions": 5, "answers": 20, "evaluations": 20},
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(
    path: Path,
    model: type,
    id_field: str,
) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required file not found: {path}")

    records: dict[str, Any] = {}

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = model.model_validate_json(line)
            except Exception as exc:
                raise ValueError(
                    f"Invalid record in {path}, line {line_number}: {exc}"
                ) from exc

            record_id = str(getattr(record, id_field))
            if record_id in records:
                raise ValueError(
                    f"Duplicate {id_field} '{record_id}' in {path}"
                )

            records[record_id] = record

    return records


def canonical_record(record: Any) -> str:
    return json.dumps(
        record.model_dump(mode="json"),
        ensure_ascii=False,
        sort_keys=True,
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Audit INTERVIEW-X expanded train/validation/test splits."
    )
    parser.add_argument(
        "--questions",
        type=Path,
        default=Path("data/pilot/INTERVIEW-X-HA-001/questions.jsonl"),
    )
    parser.add_argument(
        "--answers",
        type=Path,
        default=Path(
            "data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/"
            "answers_expanded_160.jsonl"
        ),
    )
    parser.add_argument(
        "--evaluations",
        type=Path,
        default=Path(
            "data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/"
            "ai_evaluations_expanded_160.jsonl"
        ),
    )
    parser.add_argument(
        "--split-dir",
        type=Path,
        default=Path(
            "data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/"
            "splits-160"
        ),
    )
    args = parser.parse_args()

    questions_source = read_jsonl(
        args.questions, QuestionRecord, "question_id"
    )
    answers_source = read_jsonl(
        args.answers, AnswerRecord, "answer_id"
    )
    evaluations_source = read_jsonl(
        args.evaluations, AnswerEvaluationRecord, "evaluation_id"
    )

    require(len(questions_source) == 40, "Source must contain 40 questions.")
    require(len(answers_source) == 160, "Source must contain 160 answers.")
    require(
        len(evaluations_source) == 160,
        "Source must contain 160 evaluations.",
    )

    manifest_path = args.split_dir / "split_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing split manifest: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    source_paths = {
        "questions.jsonl": args.questions,
        "answers.jsonl": args.answers,
        "evaluations.jsonl": args.evaluations,
    }

    for filename, path in source_paths.items():
        actual_hash = sha256_file(path)
        expected_hash = manifest["source_sha256"].get(filename)
        require(
            actual_hash == expected_hash,
            f"Source SHA-256 mismatch for {filename}.",
        )

    require(
        manifest.get("split_purpose") == "development_diagnostic_only",
        "Unexpected split_purpose in manifest.",
    )
    require(
        manifest.get("benchmark_ready") is False,
        "Manifest must not mark this dataset benchmark-ready.",
    )
    require(
        manifest.get("label_status") == "single_model_silver_unreviewed",
        "Unexpected label_status in manifest.",
    )

    assignment_path = args.split_dir / "split_assignments.csv"
    if not assignment_path.is_file():
        raise FileNotFoundError(f"Missing split assignments: {assignment_path}")

    assignments: dict[str, dict[str, str]] = {}
    with assignment_path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required_columns = {
            "question_id",
            "group_id",
            "split",
            "answer_count",
            "evaluation_count",
        }
        require(
            reader.fieldnames is not None
            and required_columns.issubset(reader.fieldnames),
            "split_assignments.csv is missing required columns.",
        )

        for row in reader:
            question_id = row["question_id"]
            require(
                question_id not in assignments,
                f"Duplicate question assignment: {question_id}",
            )
            require(
                row["split"] in SPLITS,
                f"Unknown split '{row['split']}' for {question_id}.",
            )
            assignments[question_id] = row

    require(
        set(assignments) == set(questions_source),
        "Assignment question IDs do not exactly match source questions.",
    )

    group_to_splits: dict[str, set[str]] = defaultdict(set)
    for question_id, row in assignments.items():
        group_to_splits[row["group_id"]].add(row["split"])
        require(
            int(row["answer_count"]) == 4,
            f"{question_id} does not have four assigned answers.",
        )
        require(
            int(row["evaluation_count"]) == 4,
            f"{question_id} does not have four assigned evaluations.",
        )

    leaked_groups = [
        group_id
        for group_id, split_names in group_to_splits.items()
        if len(split_names) != 1
    ]
    require(not leaked_groups, f"Groups cross partitions: {leaked_groups}")

    require(
        len(group_to_splits) == 40,
        "Expected 40 distinct scenario groups in this split.",
    )

    all_split_questions: dict[str, Any] = {}
    all_split_answers: dict[str, Any] = {}
    all_split_evaluations: dict[str, Any] = {}
    split_counts: dict[str, dict[str, int]] = {}
    split_id_sets: dict[str, dict[str, set[str]]] = {}

    for split_name in SPLITS:
        split_dir = args.split_dir / split_name

        q_records = read_jsonl(
            split_dir / "questions.jsonl",
            QuestionRecord,
            "question_id",
        )
        a_records = read_jsonl(
            split_dir / "answers.jsonl",
            AnswerRecord,
            "answer_id",
        )
        e_records = read_jsonl(
            split_dir / "evaluations.jsonl",
            AnswerEvaluationRecord,
            "evaluation_id",
        )

        split_id_sets[split_name] = {
            "questions": set(q_records),
            "answers": set(a_records),
            "evaluations": set(e_records),
        }

        for record_id, record in q_records.items():
            require(
                record_id not in all_split_questions,
                f"Question appears in more than one split: {record_id}",
            )
            all_split_questions[record_id] = record

        for record_id, record in a_records.items():
            require(
                record_id not in all_split_answers,
                f"Answer appears in more than one split: {record_id}",
            )
            all_split_answers[record_id] = record

        for record_id, record in e_records.items():
            require(
                record_id not in all_split_evaluations,
                f"Evaluation appears in more than one split: {record_id}",
            )
            all_split_evaluations[record_id] = record

        split_counts[split_name] = {
            "groups": len(
                {
                    assignments[qid]["group_id"]
                    for qid in q_records
                }
            ),
            "questions": len(q_records),
            "answers": len(a_records),
            "evaluations": len(e_records),
        }

        require(
            split_counts[split_name] == EXPECTED_COUNTS[split_name],
            f"Unexpected record counts in {split_name}: "
            f"{split_counts[split_name]}",
        )

        for question_id in q_records:
            require(
                assignments[question_id]["split"] == split_name,
                f"Question assignment mismatch for {question_id}.",
            )

        for answer in a_records.values():
            require(
                str(answer.question_id) in q_records,
                f"Answer {answer.answer_id} is separated from its question.",
            )

        for evaluation in e_records.values():
            require(
                str(evaluation.question_id) in q_records,
                f"Evaluation {evaluation.evaluation_id} is separated "
                "from its question.",
            )
            require(
                str(evaluation.answer_id) in a_records,
                f"Evaluation {evaluation.evaluation_id} is separated "
                "from its answer.",
            )

    require(
        set(all_split_questions) == set(questions_source),
        "Split question union differs from source questions.",
    )
    require(
        set(all_split_answers) == set(answers_source),
        "Split answer union differs from source answers.",
    )
    require(
        set(all_split_evaluations) == set(evaluations_source),
        "Split evaluation union differs from source evaluations.",
    )

    for source_id, source_record in questions_source.items():
        require(
            canonical_record(all_split_questions[source_id])
            == canonical_record(source_record),
            f"Question content changed during splitting: {source_id}",
        )

    for source_id, source_record in answers_source.items():
        require(
            canonical_record(all_split_answers[source_id])
            == canonical_record(source_record),
            f"Answer content changed during splitting: {source_id}",
        )

    for source_id, source_record in evaluations_source.items():
        require(
            canonical_record(all_split_evaluations[source_id])
            == canonical_record(source_record),
            f"Evaluation content changed during splitting: {source_id}",
        )

    answers_by_question: dict[str, list[AnswerRecord]] = defaultdict(list)
    for answer in all_split_answers.values():
        require(
            str(answer.question_id) in all_split_questions,
            f"Answer references unknown question: {answer.answer_id}",
        )
        answers_by_question[str(answer.question_id)].append(answer)

    evaluations_by_question: dict[
        str, list[AnswerEvaluationRecord]
    ] = defaultdict(list)

    dimension_sets: set[tuple[str, ...]] = set()
    label_counts: Counter[str] = Counter()
    evidence_counts: Counter[str] = Counter()

    for evaluation in all_split_evaluations.values():
        answer = all_split_answers.get(str(evaluation.answer_id))
        require(
            answer is not None,
            f"Evaluation references unknown answer: {evaluation.evaluation_id}",
        )
        validate_evaluation_against_answer(evaluation, answer)

        require(
            evaluation.evaluation_method == "model",
            f"Non-model evaluation found: {evaluation.evaluation_id}",
        )
        require(
            evaluation.review_status == "unreviewed",
            f"Reviewed status unexpectedly changed: {evaluation.evaluation_id}",
        )
        require(
            len(evaluation.dimension_scores) == 10,
            f"Evaluation does not contain 10 dimensions: "
            f"{evaluation.evaluation_id}",
        )

        dimension_ids = tuple(
            sorted(item.dimension_id for item in evaluation.dimension_scores)
        )
        dimension_sets.add(dimension_ids)
        label_counts[evaluation.overall_quality_label] += 1

        for item in evaluation.evidence_items:
            evidence_counts[item.status] += 1

        evaluations_by_question[str(evaluation.question_id)].append(evaluation)

    require(
        len(dimension_sets) == 1,
        "Evaluations do not share one consistent set of 10 dimensions.",
    )

    for question_id in questions_source:
        question_answers = answers_by_question.get(question_id, [])
        question_evaluations = evaluations_by_question.get(question_id, [])

        require(
            len(question_answers) == 4,
            f"Question {question_id} has {len(question_answers)} answers, not 4.",
        )
        require(
            len(question_evaluations) == 4,
            f"Question {question_id} has "
            f"{len(question_evaluations)} evaluations, not 4.",
        )

        answer_ids = {str(answer.answer_id) for answer in question_answers}
        evaluated_answer_ids = {
            str(evaluation.answer_id) for evaluation in question_evaluations
        }

        require(
            answer_ids == evaluated_answer_ids,
            f"Question {question_id} has missing or extra answer evaluations.",
        )

    require(
        sum(label_counts.values()) == 160,
        "Overall label count does not total 160.",
    )

    manifest_counts = manifest.get("split_counts", {})
    require(
        manifest_counts == split_counts,
        "Manifest split counts do not match independently measured counts.",
    )

    report = {
        "audit_status": "passed",
        "audit_version": "1.0.0",
        "split_purpose": manifest["split_purpose"],
        "benchmark_ready": manifest["benchmark_ready"],
        "label_status": manifest["label_status"],
        "source_checksums": "matched",
        "source_records_preserved": True,
        "duplicate_ids": "none",
        "partition_overlap": "none",
        "group_leakage": "none detected",
        "question_answer_evaluation_links": "passed",
        "answers_per_question": 4,
        "evaluations_per_question": 4,
        "rubric_dimensions_per_evaluation": 10,
        "evaluation_method": "model",
        "review_status": "unreviewed",
        "record_counts": {
            "questions": len(all_split_questions),
            "answers": len(all_split_answers),
            "evaluations": len(all_split_evaluations),
            "groups": len(group_to_splits),
        },
        "split_counts": split_counts,
        "label_counts": dict(sorted(label_counts.items())),
        "evidence_status_counts": dict(sorted(evidence_counts.items())),
        "rubric_dimension_ids": list(next(iter(dimension_sets))),
        "limitations": [
            "This is a development-diagnostic split, not a validated benchmark.",
            "Evaluation labels remain single-model silver annotations.",
            "Independent human annotation and adjudication remain outstanding.",
            "Group leakage protection depends on correctly identifying related scenarios.",
        ],
    }

    report_path = args.split_dir / "SPLIT_AUDIT_REPORT.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("INTERVIEW-X EXPANDED SPLIT AUDIT PASSED")
    print(json.dumps(report, indent=2))
    print(f"\nAudit report: {report_path}")


if __name__ == "__main__":
    main()
