from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    DimensionScore,
)
from interview_x.schemas.rubric import (
    AnswerRubric,
    validate_evaluation_against_rubric,
)
from interview_x.taxonomy.rubric_loader import load_answer_rubric

ROOT = Path(__file__).resolve().parents[2]


def complete_dimensions():
    rubric = load_answer_rubric(ROOT)

    return [
        DimensionScore(
            dimension_id=dimension.id,
            status="not_applicable",
            score=None,
            rationale="This test fixture does not assess this dimension.",
        )
        for dimension in rubric.dimensions
    ]


def sample_evaluation(version="0.1.0"):
    dimensions = complete_dimensions()
    dimensions[0] = DimensionScore(
        dimension_id="relevance",
        score=4,
        rationale="Directly addresses the central question.",
    )

    return AnswerEvaluationRecord(
        evaluation_id=uuid4(),
        answer_id=uuid4(),
        question_id=uuid4(),
        rubric_version=version,
        dimension_scores=dimensions,
        overall_quality_label="strong",
        overall_quality_rationale=(
            "The response is relevant, specific and supported by evidence."
        ),
        evaluation_method="illustrative",
        confidence=0.7,
        methodology_note="Synthetic test example, not validated.",
    )


def test_rubric_loads_and_matches_taxonomy():
    rubric = load_answer_rubric(ROOT)
    assert rubric.rubric_id == "interview_x_answer_quality"
    assert rubric.rubric_version == "0.1.0"
    assert len(rubric.dimensions) == 10


def test_rubric_rejects_duplicate_dimensions():
    import yaml

    data = yaml.safe_load(
        (ROOT / "taxonomy/answer_rubric.yaml").read_text(encoding="utf-8")
    )
    data["dimensions"].append(data["dimensions"][0])

    with pytest.raises(ValidationError, match="Duplicate rubric dimension"):
        AnswerRubric.model_validate(data)


def test_rubric_requires_all_five_rating_anchors():
    import yaml

    data = yaml.safe_load(
        (ROOT / "taxonomy/answer_rubric.yaml").read_text(encoding="utf-8")
    )
    del data["dimensions"][0]["anchors"][5]

    with pytest.raises(ValidationError, match="five scoring anchors"):
        AnswerRubric.model_validate(data)


def test_not_applicable_dimension_has_no_score():
    item = DimensionScore(
        dimension_id="ethical_judgment",
        status="not_applicable",
        score=None,
        rationale="The question does not assess ethical judgment.",
    )
    assert item.status == "not_applicable"


def test_not_applicable_dimension_rejects_numeric_score():
    with pytest.raises(ValidationError, match="must not have a score"):
        DimensionScore(
            dimension_id="ethical_judgment",
            status="not_applicable",
            score=3,
            rationale="The dimension is not relevant to the question.",
        )


def test_scored_dimension_requires_numeric_score():
    with pytest.raises(ValidationError, match="require a score"):
        DimensionScore(
            dimension_id="relevance",
            status="scored",
            score=None,
            rationale="The dimension was assessed.",
        )


def test_evaluation_must_match_rubric_version():
    rubric = load_answer_rubric(ROOT)

    with pytest.raises(ValueError, match="rubric_version"):
        validate_evaluation_against_rubric(sample_evaluation("9.9.9"), rubric)


def test_evaluation_must_use_known_dimensions():
    rubric = load_answer_rubric(ROOT)
    evaluation = sample_evaluation()

    evaluation = evaluation.model_copy(
        update={
            "dimension_scores": [
                DimensionScore(
                    dimension_id="unknown_dimension",
                    score=3,
                    rationale="This is a deliberately unknown dimension.",
                )
            ]
        }
    )

    with pytest.raises(ValueError, match="Unknown evaluation dimensions"):
        validate_evaluation_against_rubric(evaluation, rubric)


def test_human_adjudication_requires_original_evaluations():
    with pytest.raises(ValidationError, match="at least two original"):
        AnswerEvaluationRecord(
            evaluation_id=uuid4(),
            answer_id=uuid4(),
            question_id=uuid4(),
            rubric_version="0.1.0",
            dimension_scores=[
                DimensionScore(
                    dimension_id="relevance",
                    score=4,
                    rationale="The response directly addresses the question.",
                )
            ],
            overall_quality_label="strong",
            overall_quality_rationale=("The response is relevant and well supported."),
            evaluation_method="human_adjudicated",
            evaluator_id="reviewer_003",
            confidence=0.9,
        )


def test_human_adjudication_references_original_ratings():
    original_ids = [uuid4(), uuid4()]

    record = AnswerEvaluationRecord(
        evaluation_id=uuid4(),
        answer_id=uuid4(),
        question_id=uuid4(),
        rubric_version="0.1.0",
        dimension_scores=[
            DimensionScore(
                dimension_id="relevance",
                score=4,
                rationale="The answer addresses the question directly.",
            )
        ],
        overall_quality_label="strong",
        overall_quality_rationale=(
            "The adjudicated response meets the rubric requirements."
        ),
        evaluation_method="human_adjudicated",
        evaluator_id="reviewer_003",
        adjudicates_evaluation_ids=original_ids,
        confidence=0.9,
    )

    assert record.adjudicates_evaluation_ids == original_ids


def test_consensus_rejects_duplicate_evaluation_ids():
    shared_id = uuid4()

    with pytest.raises(ValidationError, match="Duplicate adjudicated"):
        AnswerEvaluationRecord(
            evaluation_id=uuid4(),
            answer_id=uuid4(),
            question_id=uuid4(),
            rubric_version="0.1.0",
            dimension_scores=[
                DimensionScore(
                    dimension_id="relevance",
                    score=3,
                    rationale="The response is partially relevant.",
                )
            ],
            overall_quality_label="acceptable",
            overall_quality_rationale=("The response meets the central requirement."),
            evaluation_method="consensus",
            adjudicates_evaluation_ids=[shared_id, shared_id],
            confidence=0.8,
        )


def test_evaluation_covers_all_rubric_dimensions():
    rubric = load_answer_rubric(ROOT)
    evaluation = sample_evaluation()

    validate_evaluation_against_rubric(evaluation, rubric)

    assert len(evaluation.dimension_scores) == len(rubric.dimensions)
    assert any(item.status == "not_applicable" for item in evaluation.dimension_scores)


def test_evaluation_cannot_silently_omit_dimensions():
    rubric = load_answer_rubric(ROOT)
    evaluation = sample_evaluation()

    incomplete = evaluation.model_copy(
        update={"dimension_scores": evaluation.dimension_scores[:-1]}
    )

    with pytest.raises(ValueError, match="Missing evaluation dimensions"):
        validate_evaluation_against_rubric(incomplete, rubric)
