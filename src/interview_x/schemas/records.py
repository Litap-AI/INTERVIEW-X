"""Core data contracts for INTERVIEW-X records."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Slug = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        pattern=r"^[a-z][a-z0-9_]*$",
    ),
]

Version = Annotated[
    str,
    StringConstraints(pattern=r"^\d+\.\d+\.\d+$"),
]

LanguageCode = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z]{2,3}(-[A-Z]{2})?$"),
]

ReviewStatus = Literal[
    "unreviewed",
    "automated_checks_passed",
    "human_reviewed",
    "expert_reviewed",
    "rejected",
]


class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProvenanceRecord(StrictRecord):
    """How a record was created, transformed, and reviewed."""

    origin_type: Literal[
        "human_authored",
        "expert_annotated",
        "ai_generated",
        "public_source_adapted",
        "synthetic_scenario",
    ]

    generation_method: Literal[
        "human_authored",
        "model_generated",
        "rule_based",
        "adapted",
        "mixed",
    ]

    source_reference: str | None = None
    source_license: str | None = None

    model_id: str | None = None
    model_revision: str | None = None
    prompt_template_version: str | None = None

    pipeline_version: Version
    created_at: datetime

    review_status: ReviewStatus = "unreviewed"
    reviewer_id: str | None = None

    @field_validator("created_at")
    @classmethod
    def require_timezone_aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_provenance(self):
        if self.generation_method == "model_generated":
            required = {
                "model_id": self.model_id,
                "model_revision": self.model_revision,
                "prompt_template_version": self.prompt_template_version,
            }
            missing = [key for key, value in required.items() if not value]
            if missing:
                raise ValueError(
                    f"Model-generated records require: {', '.join(missing)}"
                )

        if self.origin_type == "public_source_adapted" and (
            not self.source_reference or not self.source_license
        ):
            raise ValueError(
                "Adapted public records require source_reference and source_license"
            )

        if (
            self.review_status in {"human_reviewed", "expert_reviewed"}
            and not self.reviewer_id
        ):
            raise ValueError("Reviewed records require a reviewer_id")

        return self


class PsychologyMapping(StrictRecord):
    """A cautious, theory-informed mapping, not a diagnosis."""

    theory_id: Slug
    construct_id: Slug
    application_rationale: str = Field(min_length=10)

    observable_indicators: list[str] = Field(min_length=1)
    alternative_explanations: list[str] = Field(min_length=1)
    limitations: list[str] = Field(min_length=1)
    reference_ids: list[str] = Field(min_length=1)

    interpretation_status: Literal["theory_informed_not_psychometrically_validated"] = (
        "theory_informed_not_psychometrically_validated"
    )


class QuestionRecord(StrictRecord):
    """An interview question and the context needed to interpret it."""

    record_type: Literal["question"] = "question"
    schema_version: Version = "0.1.0"

    question_id: UUID
    question_text: str = Field(min_length=10, max_length=3000)
    language: LanguageCode

    question_format: Slug
    question_intents: list[Slug] = Field(min_length=1)

    job_family: Slug
    job_role: str | None = None
    seniority_level: Slug
    difficulty_level: Slug

    competency_ids: list[Slug] = Field(min_length=1)
    expected_evidence_types: list[Slug] = Field(min_length=1)

    industry_sector: Slug | None = None
    country_code: (
        Annotated[
            str,
            StringConstraints(pattern=r"^[A-Z]{2}$"),
        ]
        | None
    ) = None
    region_profile_id: Slug | None = None
    employment_context: Slug | None = None

    psychology_mappings: list[PsychologyMapping] = Field(default_factory=list)
    provenance: ProvenanceRecord

    @model_validator(mode="after")
    def validate_question_lists(self):
        for field_name in (
            "question_intents",
            "competency_ids",
            "expected_evidence_types",
        ):
            values = getattr(self, field_name)
            if len(values) != len(set(values)):
                raise ValueError(f"Duplicate values in {field_name}")

        if self.region_profile_id and not self.country_code:
            raise ValueError("A regional profile requires a country_code")

        return self


class AnswerRecord(StrictRecord):
    """A response associated with a question, without an embedded score."""

    record_type: Literal["answer"] = "answer"
    schema_version: Version = "0.1.0"

    answer_id: UUID
    question_id: UUID

    response_text: str = Field(min_length=1, max_length=15000)
    language: LanguageCode

    provenance: ProvenanceRecord


class DimensionScore(StrictRecord):
    """A scored or explicitly non-applicable rubric dimension."""

    dimension_id: Slug
    status: Literal["scored", "not_applicable"] = "scored"
    score: int | None = Field(default=None, ge=1, le=5)
    rationale: str = Field(min_length=10)

    @model_validator(mode="after")
    def validate_applicability(self):
        if self.status == "scored" and self.score is None:
            raise ValueError("Scored dimensions require a score from 1 to 5")

        if self.status == "not_applicable" and self.score is not None:
            raise ValueError("Not-applicable dimensions must not have a score")

        return self


class EvidenceItem(StrictRecord):
    """Evidence or missing evidence identified in an answer.

    Character offsets refer to the original AnswerRecord.response_text.
    """

    evidence_type: Slug
    status: Literal["present", "partial", "missing"]
    rationale: str = Field(min_length=5)

    span_start: int | None = Field(default=None, ge=0)
    span_end: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_span(self):
        if self.status == "missing":
            if self.span_start is not None or self.span_end is not None:
                raise ValueError("Missing evidence cannot have a text span")
        else:
            if self.span_start is None or self.span_end is None:
                raise ValueError("Present or partial evidence requires a text span")
            if self.span_start >= self.span_end:
                raise ValueError("Evidence span must have positive length")

        return self


class AnswerEvaluationRecord(StrictRecord):
    """An independent evaluation of an answer."""

    record_type: Literal["answer_evaluation"] = "answer_evaluation"
    schema_version: Version = "0.1.0"

    evaluation_id: UUID
    answer_id: UUID
    question_id: UUID

    rubric_version: Version

    dimension_scores: list[DimensionScore] = Field(min_length=1)
    evidence_items: list[EvidenceItem] = Field(default_factory=list)

    overall_quality_label: Literal[
        "inadequate",
        "weak",
        "acceptable",
        "strong",
        "exceptional",
    ]
    overall_quality_rationale: str = Field(min_length=10)

    evaluation_method: Literal[
        "human",
        "model",
        "human_adjudicated",
        "consensus",
        "illustrative",
    ]

    confidence: float = Field(ge=0.0, le=1.0)
    methodology_note: str | None = None

    evaluator_id: str | None = None
    evaluator_model_id: str | None = None

    # An adjudication references original independent evaluations.
    # Original reviewer records must never be overwritten.
    adjudicates_evaluation_ids: list[UUID] = Field(default_factory=list)

    review_status: ReviewStatus = "unreviewed"
    uncertainty_notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_evaluation(self):
        dimension_ids = [item.dimension_id for item in self.dimension_scores]

        if len(dimension_ids) != len(set(dimension_ids)):
            raise ValueError("Duplicate evaluation dimensions")

        if len(self.adjudicates_evaluation_ids) != len(
            set(self.adjudicates_evaluation_ids)
        ):
            raise ValueError("Duplicate adjudicated evaluation IDs")

        if self.evaluation_id in self.adjudicates_evaluation_ids:
            raise ValueError("An evaluation cannot adjudicate itself")

        if (
            self.evaluation_method in {"human", "human_adjudicated"}
            and not self.evaluator_id
        ):
            raise ValueError("Human evaluations require evaluator_id")

        if self.evaluation_method == "model" and not self.evaluator_model_id:
            raise ValueError("Model evaluations require evaluator_model_id")

        if (
            self.evaluation_method in {"human_adjudicated", "consensus"}
            and len(self.adjudicates_evaluation_ids) < 2
        ):
            raise ValueError(
                "Adjudication and consensus require at least "
                "two original evaluation IDs"
            )

        if (
            self.evaluation_method not in {"human_adjudicated", "consensus"}
            and self.adjudicates_evaluation_ids
        ):
            raise ValueError(
                "Only adjudication or consensus records may reference "
                "original evaluation IDs"
            )

        if self.evaluation_method == "illustrative":
            if not self.methodology_note:
                raise ValueError("Illustrative evaluations require methodology_note")
            if self.review_status != "unreviewed":
                raise ValueError("Illustrative evaluations must remain unreviewed")

        return self


class ConversationTurnRecord(StrictRecord):
    """One ordered interviewer or candidate turn."""

    record_type: Literal["conversation_turn"] = "conversation_turn"
    schema_version: Version = "0.1.0"

    turn_id: UUID
    conversation_id: UUID
    turn_index: int = Field(ge=0)
    parent_turn_id: UUID | None = None

    turn_type: Literal[
        "primary_question",
        "candidate_response",
        "follow_up_question",
        "clarification_response",
        "interviewer_probe",
        "closing",
    ]

    speaker: Literal["interviewer", "candidate"]
    text: str = Field(min_length=1, max_length=15000)

    question_id: UUID | None = None
    answer_id: UUID | None = None
    evaluation_id: UUID | None = None

    transition_type: Slug | None = None
    transition_rationale: str | None = None

    @model_validator(mode="after")
    def validate_turn_links(self):
        interviewer_turns = {
            "primary_question",
            "follow_up_question",
            "interviewer_probe",
            "closing",
        }
        response_turns = {
            "candidate_response",
            "clarification_response",
        }

        if self.turn_type in interviewer_turns and self.speaker != "interviewer":
            raise ValueError("This turn type requires interviewer as speaker")

        if self.turn_type in response_turns and self.speaker != "candidate":
            raise ValueError("This turn type requires candidate as speaker")

        if (
            self.turn_type
            in {
                "primary_question",
                "follow_up_question",
                "interviewer_probe",
            }
            and not self.question_id
        ):
            raise ValueError("Question turns require question_id")

        if self.turn_type in response_turns and (
            not self.answer_id or not self.question_id
        ):
            raise ValueError(
                "Candidate response turns require answer_id and question_id"
            )

        if self.evaluation_id and self.turn_type not in response_turns:
            raise ValueError("An evaluation can only be linked to a response turn")

        if self.parent_turn_id == self.turn_id:
            raise ValueError("A turn cannot be its own parent")

        return self


def validate_evaluation_against_answer(
    evaluation: AnswerEvaluationRecord,
    answer: AnswerRecord,
) -> None:
    """Validate links and evidence offsets across two separate records."""

    if evaluation.answer_id != answer.answer_id:
        raise ValueError("Evaluation answer_id does not match the answer")

    if evaluation.question_id != answer.question_id:
        raise ValueError("Evaluation question_id does not match the answer")

    text_length = len(answer.response_text)

    for item in evaluation.evidence_items:
        if item.span_end is not None and item.span_end > text_length:
            raise ValueError(
                f"Evidence span exceeds answer length: {item.evidence_type}"
            )
