"""Validate model evaluations for the 120 INTERVIEW-X generated answer variants."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)
from interview_x.taxonomy.rubric_loader import load_answer_rubric
from interview_x.schemas.rubric import validate_evaluation_against_rubric


def read_jsonl(path: Path, model):
    rows = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, 1):
            if line.strip():
                try:
                    rows.append(model.model_validate_json(line))
                except Exception as exc:
                    raise ValueError(f"{path}:{line_number}: {exc}") from exc
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path.cwd(),
        help="INTERVIEW-X repository root.",
    )
    parser.add_argument(
        "--integrated",
        type=Path,
        default=Path("data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001"),
    )
    parser.add_argument(
        "--evaluation-file",
        type=Path,
        default=Path(
            "data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/"
            "ai_evaluations_variants_120.jsonl"
        ),
    )
    args = parser.parse_args()

    repo = args.repo_root.resolve()
    integrated = args.integrated
    if not integrated.is_absolute():
        integrated = repo / integrated
    eval_path = args.evaluation_file
    if not eval_path.is_absolute():
        eval_path = repo / eval_path

    questions = read_jsonl(
        repo / "data/pilot/INTERVIEW-X-HA-001/questions.jsonl",
        QuestionRecord,
    )
    answers = read_jsonl(integrated / "answers_expanded_160.jsonl", AnswerRecord)
    evaluations = read_jsonl(eval_path, AnswerEvaluationRecord)

    question_map = {q.question_id: q for q in questions}
    answer_map = {a.answer_id: a for a in answers}
    if len(question_map) != 40:
        raise ValueError(f"Expected 40 unique questions, found {len(question_map)}")
    if len(answer_map) != 160:
        raise ValueError(f"Expected 160 unique expanded answers, found {len(answer_map)}")
    if len(evaluations) != 120:
        raise ValueError(f"Expected 120 evaluations, found {len(evaluations)}")
    if len({e.evaluation_id for e in evaluations}) != 120:
        raise ValueError("Duplicate evaluation IDs.")
    if len({e.answer_id for e in evaluations}) != 120:
        raise ValueError("Duplicate evaluated answer references.")

    rubric = load_answer_rubric(repo)
    labels = Counter()
    evidence_counts = Counter()

    for evaluation in evaluations:
        answer = answer_map.get(evaluation.answer_id)
        if answer is None:
            raise ValueError(f"Unknown answer reference: {evaluation.answer_id}")
        if answer.provenance.origin_type != "ai_generated":
            raise ValueError(f"Expected generated variant answer: {answer.answer_id}")
        if answer.question_id != evaluation.question_id:
            raise ValueError(f"Question mismatch for answer {answer.answer_id}")
        if evaluation.question_id not in question_map:
            raise ValueError(f"Unknown question reference: {evaluation.question_id}")
        validate_evaluation_against_answer(evaluation, answer)
        validate_evaluation_against_rubric(evaluation, rubric)

        if evaluation.evaluation_method != "model":
            raise ValueError("All variant evaluations must use evaluation_method='model'.")
        if evaluation.evaluator_model_id != "openai:gpt-6":
            raise ValueError("Unexpected evaluator_model_id.")
        if evaluation.review_status != "unreviewed":
            raise ValueError("Evaluations must remain unreviewed.")
        if len(evaluation.dimension_scores) != 10:
            raise ValueError("Every evaluation must contain all 10 rubric dimensions.")

        text = answer.response_text
        for item in evaluation.evidence_items:
            evidence_counts[item.status] += 1
            if item.status == "missing":
                if item.span_start is not None or item.span_end is not None:
                    raise ValueError("Missing evidence must not have offsets.")
            else:
                if item.span_start is None or item.span_end is None:
                    raise ValueError("Present/partial evidence requires offsets.")
                if not (0 <= item.span_start < item.span_end <= len(text)):
                    raise ValueError(f"Evidence span out of bounds: {evaluation.evaluation_id}")
        labels[evaluation.overall_quality_label] += 1

    if set(e.answer_id for e in evaluations) != {
        a.answer_id for a in answers if a.provenance.origin_type == "ai_generated"
    }:
        raise ValueError("Evaluation set does not cover exactly the 120 generated variants.")

    manifest = json.loads((integrated / "evaluation_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("evaluation_records") != 120:
        raise ValueError("Evaluation manifest count mismatch.")

    print("INTERVIEW-X VARIANT EVALUATION VALIDATION PASSED")
    print("Evaluations:", len(evaluations))
    print("Unique evaluation IDs: 120")
    print("Unique answer references: 120")
    print("Question-answer-evaluation links: passed")
    print("Pydantic evaluation schema: passed")
    print("Rubric 0.1.0 validation: passed")
    print("All 10 dimensions: passed")
    print("Evidence offsets: passed")
    print("Model provenance: passed")
    print("Review status: unreviewed")
    print("Label distribution:", dict(labels))
    print("Evidence statuses:", dict(evidence_counts))


if __name__ == "__main__":
    main()
