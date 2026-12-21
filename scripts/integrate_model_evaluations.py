"""Integrate and validate the original 40 plus 120 variant evaluations."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)
from interview_x.schemas.rubric import validate_evaluation_against_rubric
from interview_x.taxonomy.rubric_loader import load_answer_rubric

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "data/pilot/INTERVIEW-X-HA-001"
INTEGRATED = (
    ROOT / "data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001"
)

ORIGINAL_ANSWERS = PILOT / "answers.jsonl"
EXPANDED_ANSWERS = INTEGRATED / "answers_expanded_160.jsonl"
QUESTIONS = PILOT / "questions.jsonl"

ORIGINAL_EVALUATIONS = (
    PILOT
    / "ai_evaluations/CONSOLIDATED-MODEL-SILVER-001/"
    / "ai_evaluations_model_silver_40.jsonl"
)
VARIANT_EVALUATIONS = INTEGRATED / "ai_evaluations_variants_120.jsonl"

OUTPUT = INTEGRATED / "ai_evaluations_expanded_160.jsonl"
SUMMARY = INTEGRATED / "evaluation_summary_expanded_160.csv"
MANIFEST = INTEGRATED / "expanded_evaluation_manifest.json"


def read_jsonl(path: Path, model: type):
    if not path.is_file():
        raise FileNotFoundError(f"Missing input: {path}")

    records = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, 1):
            if line.strip():
                try:
                    records.append(model.model_validate_json(line))
                except Exception as exc:
                    raise ValueError(
                        f"{path.name}, line {line_number}: {exc}"
                    ) from exc
    return records


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_jsonl(path: Path, records: list) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            file.write(
                json.dumps(
                    record.model_dump(mode="json"),
                    ensure_ascii=False,
                ) + "\n"
            )
    temporary.replace(path)


def main() -> None:
    questions = read_jsonl(QUESTIONS, QuestionRecord)
    original_answers = read_jsonl(ORIGINAL_ANSWERS, AnswerRecord)
    expanded_answers = read_jsonl(EXPANDED_ANSWERS, AnswerRecord)

    original_evaluations = read_jsonl(
        ORIGINAL_EVALUATIONS, AnswerEvaluationRecord
    )
    variant_evaluations = read_jsonl(
        VARIANT_EVALUATIONS, AnswerEvaluationRecord
    )

    if len(questions) != 40 or len({q.question_id for q in questions}) != 40:
        raise ValueError("Expected exactly 40 unique pilot questions.")

    if len(original_answers) != 40:
        raise ValueError("Expected exactly 40 original pilot answers.")

    if len(expanded_answers) != 160:
        raise ValueError("Expected exactly 160 expanded answers.")

    if len(original_evaluations) != 40:
        raise ValueError("Expected exactly 40 original evaluations.")

    if len(variant_evaluations) != 120:
        raise ValueError("Expected exactly 120 variant evaluations.")

    question_map = {q.question_id: q for q in questions}
    answer_map = {a.answer_id: a for a in expanded_answers}

    if len(answer_map) != 160:
        raise ValueError("Duplicate answer IDs in expanded dataset.")

    original_ids = {a.answer_id for a in original_answers}
    expanded_original_ids = {
        a.answer_id
        for a in expanded_answers
        if a.answer_id in original_ids
    }
    generated_ids = {
        a.answer_id
        for a in expanded_answers
        if a.provenance.origin_type == "ai_generated"
    }

    if expanded_original_ids != original_ids:
        raise ValueError("Original answers are not preserved in expanded data.")

    if len(generated_ids) != 120:
        raise ValueError("Expected exactly 120 AI-generated variant answers.")

    if any(a.question_id not in question_map for a in expanded_answers):
        raise ValueError("An answer references an unknown question.")

    all_evaluations = original_evaluations + variant_evaluations

    evaluation_ids = [e.evaluation_id for e in all_evaluations]
    evaluated_answer_ids = [e.answer_id for e in all_evaluations]

    if len(set(evaluation_ids)) != 160:
        raise ValueError("Duplicate evaluation IDs.")

    if len(set(evaluated_answer_ids)) != 160:
        raise ValueError("Duplicate evaluation-to-answer references.")

    if set(evaluated_answer_ids) != set(answer_map):
        raise ValueError("Evaluations do not cover exactly all 160 answers.")

    if {e.answer_id for e in original_evaluations} != original_ids:
        raise ValueError("Original evaluations do not cover original answers.")

    if {e.answer_id for e in variant_evaluations} != generated_ids:
        raise ValueError("Variant evaluations do not cover generated answers.")

    rubric = load_answer_rubric(ROOT)

    label_counts = Counter()
    evidence_counts = Counter()
    dimension_status_counts = Counter()

    for evaluation in all_evaluations:
        answer = answer_map.get(evaluation.answer_id)

        if answer is None:
            raise ValueError("Evaluation references an unknown answer.")

        if answer.question_id != evaluation.question_id:
            raise ValueError("Evaluation question-answer mismatch.")

        if evaluation.question_id not in question_map:
            raise ValueError("Evaluation references an unknown question.")

        validate_evaluation_against_answer(evaluation, answer)
        validate_evaluation_against_rubric(evaluation, rubric)

        if evaluation.evaluation_method != "model":
            raise ValueError("Expected model-generated evaluations only.")

        if evaluation.evaluator_model_id != "openai:gpt-6":
            raise ValueError("Unexpected evaluator model.")

        if evaluation.review_status != "unreviewed":
            raise ValueError("All model evaluations must remain unreviewed.")

        if len(evaluation.dimension_scores) != 10:
            raise ValueError("Every evaluation must contain 10 dimensions.")

        for dimension in evaluation.dimension_scores:
            dimension_status_counts[
                f"{dimension.dimension_id}:{dimension.status}"
            ] += 1

        for item in evaluation.evidence_items:
            evidence_counts[item.status] += 1

        label_counts[evaluation.overall_quality_label] += 1

    INTEGRATED.mkdir(parents=True, exist_ok=True)

    write_jsonl(OUTPUT, all_evaluations)

    with SUMMARY.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "evaluation_id",
                "answer_id",
                "question_id",
                "overall_quality_label",
                "evaluator_model_id",
                "evaluation_method",
                "review_status",
                "evidence_item_count",
            ],
            lineterminator="\n",
        )
        writer.writeheader()

        for evaluation in all_evaluations:
            writer.writerow({
                "evaluation_id": str(evaluation.evaluation_id),
                "answer_id": str(evaluation.answer_id),
                "question_id": str(evaluation.question_id),
                "overall_quality_label": evaluation.overall_quality_label,
                "evaluator_model_id": evaluation.evaluator_model_id,
                "evaluation_method": evaluation.evaluation_method,
                "review_status": evaluation.review_status,
                "evidence_item_count": len(evaluation.evidence_items),
            })

    manifest = {
        "dataset": "INTERVIEW-X",
        "package_id": "EXPANDED-MODEL-SILVER-EVALUATIONS-160-001",
        "version": "0.1.0",
        "pilot_id": "INTERVIEW-X-HA-001",
        "rubric_version": rubric.rubric_version,
        "record_counts": {
            "questions": 40,
            "original_answers": 40,
            "generated_variant_answers": 120,
            "total_answers": 160,
            "original_evaluations": 40,
            "variant_evaluations": 120,
            "total_evaluations": 160,
        },
        "evaluation_provenance": {
            "method": "model",
            "model_id": "openai:gpt-6",
            "review_status": "unreviewed",
            "human_review_performed": False,
            "confidence_calibrated": False,
            "gold_labels_claimed": False,
        },
        "label_distribution": dict(label_counts),
        "evidence_status_counts": dict(evidence_counts),
        "dimension_status_counts": dict(dimension_status_counts),
        "source_hashes": {
            "questions": sha256(QUESTIONS),
            "original_answers": sha256(ORIGINAL_ANSWERS),
            "expanded_answers": sha256(EXPANDED_ANSWERS),
            "original_evaluations": sha256(ORIGINAL_EVALUATIONS),
            "variant_evaluations": sha256(VARIANT_EVALUATIONS),
        },
        "output_hashes": {
            "evaluations": sha256(OUTPUT),
            "summary": sha256(SUMMARY),
        },
        "validation": {
            "unique_evaluation_ids": "passed",
            "unique_answer_references": "passed",
            "complete_160_answer_coverage": "passed",
            "question_answer_links": "passed",
            "pydantic_schema": "passed",
            "rubric_validation": "passed",
            "evidence_offset_validation": "passed",
            "model_provenance": "passed",
            "review_status": "passed",
        },
        "limitations": [
            "All evaluations are model-generated and unreviewed.",
            "Original and variant evaluations are not independent human labels.",
            "Confidence values are not calibrated probabilities.",
            "This package is for development diagnostics, not benchmark claims.",
            "Human review is required before research validation claims.",
        ],
        "files": [
            OUTPUT.name,
            SUMMARY.name,
            MANIFEST.name,
        ],
    }

    temporary_manifest = MANIFEST.with_suffix(".json.tmp")
    temporary_manifest.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary_manifest.replace(MANIFEST)

    print("EXPANDED EVALUATION INTEGRATION PASSED")
    print("Questions:", len(questions))
    print("Original answers:", len(original_answers))
    print("Generated variants:", len(generated_ids))
    print("Combined answers:", len(expanded_answers))
    print("Original evaluations:", len(original_evaluations))
    print("Variant evaluations:", len(variant_evaluations))
    print("Combined evaluations:", len(all_evaluations))
    print("Label distribution:", dict(label_counts))
    print("Evidence statuses:", dict(evidence_counts))
    print("Output:", OUTPUT.relative_to(ROOT))
    print("Manifest:", MANIFEST.relative_to(ROOT))


if __name__ == "__main__":
    main()
