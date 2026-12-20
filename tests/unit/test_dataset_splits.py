"""Tests for leakage-aware dataset splitting."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from interview_x.dataset_splits import (
    DatasetSplitError,
    _allocate_counts,
    build_group_assignments,
)
from interview_x.schemas.records import ProvenanceRecord, QuestionRecord


def make_question(question_id: UUID, question_format: str) -> QuestionRecord:
    return QuestionRecord(
        question_id=question_id,
        question_text=f"Explain a work-related scenario for {question_id}.",
        language="en",
        question_format=question_format,
        question_intents=["assess_problem_solving"],
        job_family="business_and_operations",
        seniority_level="mid_level",
        difficulty_level="applied",
        competency_ids=["problem_solving"],
        expected_evidence_types=["reasoning"],
        country_code="IN",
        region_profile_id="india",
        provenance=ProvenanceRecord(
            origin_type="synthetic_scenario",
            generation_method="human_authored",
            pipeline_version="0.1.0",
            created_at=datetime.now(timezone.utc),
            review_status="unreviewed",
        ),
    )


def test_allocation_for_eight_groups_is_six_one_one():
    ratios = {"train": 0.70, "validation": 0.15, "test": 0.15}
    assert _allocate_counts(8, ratios) == {
        "train": 6,
        "validation": 1,
        "test": 1,
    }


def test_every_question_in_override_group_has_same_split():
    questions = [make_question(uuid4(), "behavioral_past") for _ in range(8)]
    ids = [str(question.question_id) for question in questions]
    overrides = {
        ids[0]: "shared_scenario_A",
        ids[1]: "shared_scenario_A",
    }

    question_splits, question_groups = build_group_assignments(
        questions,
        group_overrides=overrides,
        seed=42,
    )

    assert question_groups[ids[0]] == question_groups[ids[1]]
    assert question_splits[ids[0]] == question_splits[ids[1]]


def test_split_assignment_is_deterministic():
    questions = [make_question(uuid4(), "behavioral_past") for _ in range(12)]
    first, _ = build_group_assignments(questions, seed=777)
    second, _ = build_group_assignments(questions, seed=777)
    assert first == second


def test_question_formats_are_stratified():
    questions = [make_question(uuid4(), "behavioral_past") for _ in range(8)] + [
        make_question(uuid4(), "case_problem_solving") for _ in range(8)
    ]

    assignments, _ = build_group_assignments(questions, seed=20261220)
    counts = {"behavioral_past": {}, "case_problem_solving": {}}
    by_id = {str(question.question_id): question for question in questions}

    for question_id, split_name in assignments.items():
        question_format = by_id[question_id].question_format
        counts[question_format][split_name] = (
            counts[question_format].get(split_name, 0) + 1
        )

    assert counts["behavioral_past"] == {"train": 6, "validation": 1, "test": 1}
    assert counts["case_problem_solving"] == {"train": 6, "validation": 1, "test": 1}


def test_unknown_override_is_rejected():
    question = make_question(uuid4(), "behavioral_past")
    with pytest.raises(DatasetSplitError, match="unknown question IDs"):
        build_group_assignments(
            [question],
            group_overrides={"not-a-question-id": "group-a"},
        )


def test_ratios_must_sum_to_one():
    question = make_question(uuid4(), "behavioral_past")
    with pytest.raises(DatasetSplitError, match="sum to 1.0"):
        build_group_assignments(
            [question],
            ratios={"train": 0.8, "validation": 0.1, "test": 0.2},
        )
