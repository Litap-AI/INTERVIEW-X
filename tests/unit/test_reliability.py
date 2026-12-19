from uuid import uuid4

import pytest

from interview_x.evaluation.reliability import (
    krippendorff_alpha_ordinal,
    summarize_human_dimension_agreement,
    weighted_cohen_kappa,
)
from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    DimensionScore,
)


def make_human_evaluation(
    answer_id,
    reviewer_id,
    score,
    *,
    status="scored",
):
    return AnswerEvaluationRecord(
        evaluation_id=uuid4(),
        answer_id=answer_id,
        question_id=uuid4(),
        rubric_version="0.1.0",
        dimension_scores=[
            DimensionScore(
                dimension_id="relevance",
                status=status,
                score=score,
                rationale="The rating follows the defined rubric anchor.",
            )
        ],
        overall_quality_label="acceptable",
        overall_quality_rationale=("This is a synthetic test evaluation."),
        evaluation_method="human",
        evaluator_id=reviewer_id,
        confidence=0.9,
    )


def test_weighted_cohen_kappa_perfect_agreement():
    a = {"q1": 1, "q2": 2, "q3": 4, "q4": 5}
    b = {"q1": 1, "q2": 2, "q3": 4, "q4": 5}

    result = weighted_cohen_kappa(a, b)

    assert result["value"] == pytest.approx(1.0)
    assert result["exact_agreement"] == 1.0


def test_weighted_kappa_recognizes_near_agreement():
    a = {"q1": 1, "q2": 3, "q3": 5}
    b = {"q1": 2, "q2": 3, "q3": 4}

    linear = weighted_cohen_kappa(a, b, weighting="linear")
    quadratic = weighted_cohen_kappa(a, b, weighting="quadratic")

    assert linear["n_units"] == 3
    assert quadratic["n_units"] == 3
    assert linear["exact_agreement"] == pytest.approx(1 / 3)
    assert quadratic["value"] is not None


def test_weighted_kappa_uses_only_matched_units():
    a = {"q1": 3, "q2": 4}
    b = {"q2": 4, "q3": 5}

    result = weighted_cohen_kappa(a, b)

    assert result["n_units"] == 1
    assert result["exact_agreement"] == 1.0


def test_weighted_kappa_reports_undefined_for_constant_ratings():
    a = {"q1": 3, "q2": 3, "q3": 3}
    b = {"q1": 3, "q2": 3, "q3": 3}

    result = weighted_cohen_kappa(a, b)

    assert result["value"] is None
    assert "undefined" in result["reason"]


def test_weighted_kappa_rejects_invalid_scores():
    with pytest.raises(ValueError, match="outside"):
        weighted_cohen_kappa({"q1": 8}, {"q1": 4})


def test_ordinal_alpha_perfect_agreement():
    ratings = {
        "q1": [1, 1, 1],
        "q2": [2, 2, 2],
        "q3": [4, 4, 4],
        "q4": [5, 5, 5],
    }

    result = krippendorff_alpha_ordinal(ratings)

    assert result["value"] == pytest.approx(1.0)
    assert result["n_units"] == 4


def test_ordinal_alpha_accepts_variable_number_of_raters():
    ratings = {
        "q1": [1, 1],
        "q2": [2, 2, 2],
        "q3": [4, 4, 5],
        "q4": [5, 5],
    }

    result = krippendorff_alpha_ordinal(ratings)

    assert result["value"] is not None
    assert result["n_units"] == 4


def test_ordinal_alpha_ignores_single_rating_units():
    ratings = {
        "q1": [1, 1],
        "q2": [3],
        "q3": [5, 5],
        "q4": [4],
    }

    result = krippendorff_alpha_ordinal(ratings)

    assert result["n_units"] == 2


def test_ordinal_alpha_reports_undefined_for_zero_expected_disagreement():
    ratings = {
        "q1": [3, 3],
        "q2": [3, 3],
        "q3": [3, 3],
    }

    result = krippendorff_alpha_ordinal(ratings)

    assert result["value"] is None
    assert "undefined" in result["reason"]


def test_summary_separates_applicability_from_score_agreement():
    answer_a = uuid4()
    answer_b = uuid4()

    evaluations = [
        make_human_evaluation(answer_a, "reviewer_a", 4),
        make_human_evaluation(answer_a, "reviewer_b", 3),
        make_human_evaluation(answer_b, "reviewer_a", None, status="not_applicable"),
        make_human_evaluation(answer_b, "reviewer_b", 3, status="scored"),
    ]

    report = summarize_human_dimension_agreement(
        evaluations,
        "relevance",
    )

    assert report["number_of_reviewers"] == 2
    assert report["number_of_answers"] == 2
    assert report["applicability_pair_count"] == 2
    assert report["applicability_exact_agreement"] == pytest.approx(0.5)
    assert report["score_pair_count"] == 1
    assert report["score_exact_agreement"] == 0.0


def test_summary_rejects_duplicate_reviewer_rating_for_same_answer():
    answer_id = uuid4()

    evaluations = [
        make_human_evaluation(answer_id, "reviewer_a", 4),
        make_human_evaluation(answer_id, "reviewer_a", 5),
    ]

    with pytest.raises(ValueError, match="multiple independent ratings"):
        summarize_human_dimension_agreement(evaluations, "relevance")


def test_summary_excludes_model_and_illustrative_ratings():
    human = make_human_evaluation(uuid4(), "reviewer_a", 4)

    model = AnswerEvaluationRecord(
        evaluation_id=uuid4(),
        answer_id=uuid4(),
        question_id=uuid4(),
        rubric_version="0.1.0",
        dimension_scores=[
            DimensionScore(
                dimension_id="relevance",
                score=1,
                rationale="Synthetic model rating.",
            )
        ],
        overall_quality_label="weak",
        overall_quality_rationale="Synthetic model test.",
        evaluation_method="model",
        evaluator_model_id="test-model",
        confidence=0.8,
    )

    report = summarize_human_dimension_agreement(
        [human, model],
        "relevance",
    )

    assert report["reviewers"] == ["reviewer_a"]
    assert report["number_of_answers"] == 1
    assert report["score_pair_count"] == 0
