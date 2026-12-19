from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    ConversationTurnRecord,
    EvidenceItem,
    ProvenanceRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)
from interview_x.taxonomy.loader import load_taxonomy_files
from interview_x.taxonomy.record_validator import validate_question_taxonomy

ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]


def provenance() -> ProvenanceRecord:
    return ProvenanceRecord(
        origin_type="synthetic_scenario",
        generation_method="rule_based",
        pipeline_version="0.1.0",
        created_at=datetime.now(UTC),
        review_status="unreviewed",
    )


def question() -> QuestionRecord:
    return QuestionRecord(
        question_id=uuid4(),
        question_text="Describe a time you resolved a team disagreement.",
        language="en",
        question_format="behavioral_past",
        question_intents=["elicit_past_evidence"],
        job_family="software_engineering",
        seniority_level="mid_level",
        difficulty_level="applied",
        competency_ids=["conflict_management"],
        expected_evidence_types=["action_taken", "outcome"],
        country_code="IN",
        region_profile_id="india",
        provenance=provenance(),
    )


def answer(question_id):
    return AnswerRecord(
        answer_id=uuid4(),
        question_id=question_id,
        response_text=(
            "I organised a discussion, clarified responsibilities, "
            "and helped the team agree on a delivery plan."
        ),
        language="en",
        provenance=provenance(),
    )


def test_question_record_is_valid():
    record = question()
    assert record.record_type == "question"


def test_question_labels_match_taxonomy():
    taxonomy, _ = load_taxonomy_files(ROOT)
    validate_question_taxonomy(question(), taxonomy)


def test_unsupported_question_format_is_rejected_by_taxonomy():
    taxonomy, _ = load_taxonomy_files(ROOT)
    record = question()
    record = record.model_copy(update={"question_format": "invalid_format"})

    with pytest.raises(ValueError, match="Unsupported question_format"):
        validate_question_taxonomy(record, taxonomy)


def test_model_generated_provenance_requires_model_metadata():
    with pytest.raises(ValidationError, match="Model-generated records require"):
        ProvenanceRecord(
            origin_type="ai_generated",
            generation_method="model_generated",
            pipeline_version="0.1.0",
            created_at=datetime.now(UTC),
        )


def test_public_adaptation_requires_source_and_license():
    with pytest.raises(ValidationError, match="source_reference"):
        ProvenanceRecord(
            origin_type="public_source_adapted",
            generation_method="adapted",
            pipeline_version="0.1.0",
            created_at=datetime.now(UTC),
        )


def test_naive_datetime_is_rejected():
    with pytest.raises(ValidationError, match="timezone"):
        ProvenanceRecord(
            origin_type="human_authored",
            generation_method="human_authored",
            pipeline_version="0.1.0",
            created_at=datetime(2026, 1, 1),
        )


def test_answer_evaluation_and_evidence_links():
    q = question()
    a = answer(q.question_id)

    evaluation = AnswerEvaluationRecord(
        evaluation_id=uuid4(),
        answer_id=a.answer_id,
        question_id=q.question_id,
        rubric_version="0.1.0",
        dimension_scores=[
            {
                "dimension_id": "relevance",
                "score": 4,
                "rationale": "The response directly addresses the question.",
            }
        ],
        evidence_items=[
            {
                "evidence_type": "action_taken",
                "status": "present",
                "rationale": "The response identifies a concrete action.",
                "span_start": 3,
                "span_end": 27,
            },
            {
                "evidence_type": "measurable_result",
                "status": "missing",
                "rationale": "No measurable outcome is supplied.",
            },
        ],
        overall_quality_label="acceptable",
        overall_quality_rationale=(
            "The response is evaluated against the question and relevant evidence."
        ),
        evaluation_method="human",
        evaluator_id="reviewer_001",
        confidence=0.85,
    )

    validate_evaluation_against_answer(evaluation, a)


def test_evidence_span_cannot_exceed_answer():
    q = question()
    a = answer(q.question_id)

    evaluation = AnswerEvaluationRecord(
        evaluation_id=uuid4(),
        answer_id=a.answer_id,
        question_id=q.question_id,
        rubric_version="0.1.0",
        dimension_scores=[
            {
                "dimension_id": "relevance",
                "score": 3,
                "rationale": "The answer is partially relevant.",
            }
        ],
        evidence_items=[
            {
                "evidence_type": "action_taken",
                "status": "present",
                "rationale": "An action is described.",
                "span_start": 0,
                "span_end": len(a.response_text) + 10,
            }
        ],
        overall_quality_label="acceptable",
        overall_quality_rationale=(
            "The response is evaluated against the question and relevant evidence."
        ),
        evaluation_method="model",
        evaluator_model_id="example-model",
        confidence=0.7,
    )

    with pytest.raises(ValueError, match="exceeds answer length"):
        validate_evaluation_against_answer(evaluation, a)


def test_missing_evidence_cannot_have_a_span():
    with pytest.raises(ValidationError, match="cannot have a text span"):
        EvidenceItem(
            evidence_type="outcome",
            status="missing",
            rationale="No outcome was provided.",
            span_start=0,
            span_end=5,
        )


def test_conversation_turn_requires_correct_links():
    q = question()

    turn = ConversationTurnRecord(
        turn_id=uuid4(),
        conversation_id=uuid4(),
        turn_index=0,
        turn_type="primary_question",
        speaker="interviewer",
        text=q.question_text,
        question_id=q.question_id,
    )

    assert turn.turn_type == "primary_question"


def test_conversation_turn_rejects_wrong_speaker():
    with pytest.raises(ValidationError, match="requires interviewer"):
        ConversationTurnRecord(
            turn_id=uuid4(),
            conversation_id=uuid4(),
            turn_index=0,
            turn_type="primary_question",
            speaker="candidate",
            text="Describe a difficult situation.",
            question_id=uuid4(),
        )


def test_json_schema_export_creates_four_contracts(tmp_path):
    import json

    from interview_x.schemas.export import export_json_schemas

    exported = export_json_schemas(tmp_path)

    assert len(exported) == 4

    expected_names = {
        "question-record.schema.json",
        "answer-record.schema.json",
        "answer-evaluation-record.schema.json",
        "conversation-turn-record.schema.json",
    }

    assert {path.name for path in exported} == expected_names

    for path in exported:
        schema = json.loads(path.read_text(encoding="utf-8"))

        assert schema["$schema"] == ("https://json-schema.org/draft/2020-12/schema")
        assert "$id" in schema
        assert "properties" in schema
        assert "required" in schema


def test_illustrative_evaluation_requires_methodology_note():
    with pytest.raises(ValidationError, match="require methodology_note"):
        AnswerEvaluationRecord(
            evaluation_id=uuid4(),
            answer_id=uuid4(),
            question_id=uuid4(),
            rubric_version="0.1.0",
            dimension_scores=[
                {
                    "dimension_id": "relevance",
                    "score": 3,
                    "rationale": "Illustrative relevance assessment.",
                }
            ],
            overall_quality_label="acceptable",
            overall_quality_rationale=(
                "The response is evaluated against the question and relevant evidence."
            ),
            evaluation_method="illustrative",
            confidence=0.7,
        )


def test_serialized_demo_bundle_passes_integrity_validation():
    from interview_x.io.bundle import validate_bundle

    report = validate_bundle(
        ROOT / "data" / "examples" / "interview_x_demo_001",
        ROOT,
    )

    assert report["status"] == "valid"
    assert report["record_counts"]["questions"] == 2
    assert report["record_counts"]["answers"] == 4
    assert report["record_counts"]["evaluations"] == 4
    assert report["record_counts"]["conversation_turns"] == 4


def test_bundle_rejects_mismatched_manifest_count(tmp_path):
    import json
    import shutil

    from interview_x.io.bundle import (
        BundleValidationError,
        validate_bundle,
    )

    source = ROOT / "data" / "examples" / "interview_x_demo_001"
    destination = tmp_path / "broken_bundle"
    shutil.copytree(source, destination)

    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["record_counts"]["answers"] = 999
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(BundleValidationError, match="Manifest counts"):
        validate_bundle(destination, ROOT)
