from uuid import uuid4

import pytest

from interview_x.io.bundle import (
    BundleValidationError,
    validate_adjudication_links,
)
from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    DimensionScore,
)


def make_evaluation(
    answer_id,
    question_id,
    method,
    reviewer=None,
    adjudicates=None,
    rubric_version="0.1.0",
):
    return AnswerEvaluationRecord(
        evaluation_id=uuid4(),
        answer_id=answer_id,
        question_id=question_id,
        rubric_version=rubric_version,
        dimension_scores=[
            DimensionScore(
                dimension_id="relevance",
                score=4,
                rationale="The response directly addresses the question.",
            )
        ],
        overall_quality_label="strong",
        overall_quality_rationale=(
            "The response provides relevant supporting evidence."
        ),
        evaluation_method=method,
        evaluator_id=reviewer,
        adjudicates_evaluation_ids=adjudicates or [],
        confidence=0.85,
        methodology_note=(
            "Synthetic illustrative test." if method == "illustrative" else None
        ),
        evaluator_model_id="test-model" if method == "model" else None,
    )


def human_pair(answer_id=None, question_id=None):
    answer_id = answer_id or uuid4()
    question_id = question_id or uuid4()

    first = make_evaluation(answer_id, question_id, "human", reviewer="reviewer_a")
    second = make_evaluation(answer_id, question_id, "human", reviewer="reviewer_b")

    return answer_id, question_id, first, second


def test_valid_independent_human_adjudication():
    answer_id, question_id, first, second = human_pair()

    adjudication = make_evaluation(
        answer_id,
        question_id,
        "human_adjudicated",
        reviewer="independent_adjudicator",
        adjudicates=[first.evaluation_id, second.evaluation_id],
    )

    validate_adjudication_links([first, second, adjudication])


def test_adjudication_rejects_missing_original_evaluation():
    answer_id, question_id, first, _ = human_pair()

    adjudication = make_evaluation(
        answer_id,
        question_id,
        "human_adjudicated",
        reviewer="independent_adjudicator",
        adjudicates=[first.evaluation_id, uuid4()],
    )

    with pytest.raises(BundleValidationError, match="unknown evaluation"):
        validate_adjudication_links([first, adjudication])


def test_adjudication_rejects_non_human_original():
    answer_id, question_id, first, _ = human_pair()

    model = make_evaluation(answer_id, question_id, "model")

    adjudication = make_evaluation(
        answer_id,
        question_id,
        "human_adjudicated",
        reviewer="independent_adjudicator",
        adjudicates=[first.evaluation_id, model.evaluation_id],
    )

    with pytest.raises(BundleValidationError, match="human evaluations"):
        validate_adjudication_links([first, model, adjudication])


def test_adjudication_rejects_different_answers():
    answer_id, question_id, first, second = human_pair()

    second = second.model_copy(update={"answer_id": uuid4()})

    adjudication = make_evaluation(
        answer_id,
        question_id,
        "human_adjudicated",
        reviewer="independent_adjudicator",
        adjudicates=[first.evaluation_id, second.evaluation_id],
    )

    with pytest.raises(BundleValidationError, match="same answer"):
        validate_adjudication_links([first, second, adjudication])


def test_adjudication_rejects_different_rubric_versions():
    answer_id, question_id, first, second = human_pair()

    second = second.model_copy(update={"rubric_version": "0.2.0"})

    adjudication = make_evaluation(
        answer_id,
        question_id,
        "human_adjudicated",
        reviewer="independent_adjudicator",
        adjudicates=[first.evaluation_id, second.evaluation_id],
    )

    with pytest.raises(BundleValidationError, match="same rubric version"):
        validate_adjudication_links([first, second, adjudication])


def test_adjudication_rejects_same_reviewer_twice():
    answer_id, question_id = uuid4(), uuid4()

    first = make_evaluation(answer_id, question_id, "human", reviewer="reviewer_a")
    second = make_evaluation(answer_id, question_id, "human", reviewer="reviewer_a")

    adjudication = make_evaluation(
        answer_id,
        question_id,
        "human_adjudicated",
        reviewer="independent_adjudicator",
        adjudicates=[first.evaluation_id, second.evaluation_id],
    )

    with pytest.raises(BundleValidationError, match="distinct reviewers"):
        validate_adjudication_links([first, second, adjudication])


def test_adjudicator_cannot_be_an_original_reviewer():
    answer_id, question_id, first, second = human_pair()

    adjudication = make_evaluation(
        answer_id,
        question_id,
        "human_adjudicated",
        reviewer="reviewer_a",
        adjudicates=[first.evaluation_id, second.evaluation_id],
    )

    with pytest.raises(BundleValidationError, match="independent"):
        validate_adjudication_links([first, second, adjudication])
