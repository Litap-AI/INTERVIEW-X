"""Load and validate serialized INTERVIEW-X dataset bundles."""

import json
from collections import defaultdict
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    ConversationTurnRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)
from interview_x.taxonomy.loader import load_taxonomy_files
from interview_x.taxonomy.record_validator import validate_question_taxonomy

T = TypeVar("T", bound=BaseModel)


class BundleValidationError(ValueError):
    """Raised when a serialized dataset bundle fails validation."""


def read_jsonl(path: Path, model: type[T]) -> list[T]:
    records = []

    if not path.is_file():
        raise BundleValidationError(f"Missing dataset file: {path}")

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                records.append(model.model_validate_json(line))
            except (ValidationError, ValueError) as exc:
                raise BundleValidationError(
                    f"Invalid record in {path.name}, line {line_number}: {exc}"
                ) from exc

    return records


def ensure_unique_ids(records: list, field: str, label: str) -> dict:
    result = {}

    for record in records:
        record_id = getattr(record, field)
        if record_id in result:
            raise BundleValidationError(
                f"Duplicate {label} ID: {record_id}"
            )
        result[record_id] = record

    return result


def validate_bundle(bundle_dir: Path, repository_root: Path) -> dict:
    """Validate schemas, metadata, counts, foreign keys and conversations."""

    try:
        manifest = json.loads(
            (bundle_dir / "manifest.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise BundleValidationError(f"Cannot read bundle manifest: {exc}") from exc

    questions = read_jsonl(bundle_dir / "questions.jsonl", QuestionRecord)
    answers = read_jsonl(bundle_dir / "answers.jsonl", AnswerRecord)
    evaluations = read_jsonl(
        bundle_dir / "evaluations.jsonl", AnswerEvaluationRecord
    )
    turns = read_jsonl(
        bundle_dir / "conversation_turns.jsonl", ConversationTurnRecord
    )

    question_map = ensure_unique_ids(questions, "question_id", "question")
    answer_map = ensure_unique_ids(answers, "answer_id", "answer")
    evaluation_map = ensure_unique_ids(
        evaluations, "evaluation_id", "evaluation"
    )
    turn_map = ensure_unique_ids(turns, "turn_id", "turn")

    taxonomy, _india = load_taxonomy_files(repository_root)

    for question in questions:
        validate_question_taxonomy(question, taxonomy)

    for answer in answers:
        if answer.question_id not in question_map:
            raise BundleValidationError(
                f"Answer {answer.answer_id} references an unknown question"
            )

    for evaluation in evaluations:
        answer = answer_map.get(evaluation.answer_id)
        if answer is None:
            raise BundleValidationError(
                f"Evaluation {evaluation.evaluation_id} references an unknown answer"
            )
        validate_evaluation_against_answer(evaluation, answer)

    conversations = defaultdict(list)

    for turn in turns:
        if turn.question_id and turn.question_id not in question_map:
            raise BundleValidationError(
                f"Turn {turn.turn_id} references an unknown question"
            )

        if turn.answer_id:
            answer = answer_map.get(turn.answer_id)
            if answer is None:
                raise BundleValidationError(
                    f"Turn {turn.turn_id} references an unknown answer"
                )
            if answer.question_id != turn.question_id:
                raise BundleValidationError(
                    f"Turn {turn.turn_id} links a mismatched question and answer"
                )

        if turn.evaluation_id:
            evaluation = evaluation_map.get(turn.evaluation_id)
            if evaluation is None:
                raise BundleValidationError(
                    f"Turn {turn.turn_id} references an unknown evaluation"
                )
            if evaluation.answer_id != turn.answer_id:
                raise BundleValidationError(
                    f"Turn {turn.turn_id} links a mismatched evaluation"
                )

        conversations[turn.conversation_id].append(turn)

    for conversation_id, conversation_turns in conversations.items():
        ordered = sorted(conversation_turns, key=lambda item: item.turn_index)
        indices = [item.turn_index for item in ordered]

        if len(indices) != len(set(indices)):
            raise BundleValidationError(
                f"Duplicate turn indices in conversation {conversation_id}"
            )

        for turn in ordered:
            if turn.parent_turn_id is None:
                continue

            parent = turn_map.get(turn.parent_turn_id)
            if parent is None or parent.conversation_id != conversation_id:
                raise BundleValidationError(
                    f"Turn {turn.turn_id} has an invalid parent reference"
                )
            if parent.turn_index >= turn.turn_index:
                raise BundleValidationError(
                    f"Turn {turn.turn_id} has a non-causal parent reference"
                )

    actual_counts = {
        "questions": len(questions),
        "answers": len(answers),
        "evaluations": len(evaluations),
        "conversation_turns": len(turns),
    }

    if manifest.get("record_counts") != actual_counts:
        raise BundleValidationError(
            f"Manifest counts do not match actual records: {actual_counts}"
        )

    if manifest.get("synthetic_only"):
        if any(q.provenance.origin_type != "synthetic_scenario" for q in questions):
            raise BundleValidationError(
                "Synthetic-only bundle contains a non-synthetic question"
            )
        if any(a.provenance.origin_type != "synthetic_scenario" for a in answers):
            raise BundleValidationError(
                "Synthetic-only bundle contains a non-synthetic answer"
            )
        if any(e.evaluation_method != "illustrative" for e in evaluations):
            raise BundleValidationError(
                "Synthetic-only demo evaluations must be illustrative"
            )

    return {
        "dataset_id": manifest.get("dataset_id"),
        "dataset_version": manifest.get("dataset_version"),
        "record_counts": actual_counts,
        "conversation_count": len(conversations),
        "status": "valid",
    }
