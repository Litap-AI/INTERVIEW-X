"""Typed evaluation-rubric contracts and cross-validation."""

from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)

from interview_x.schemas.records import AnswerEvaluationRecord


class RubricModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RatingScale(RubricModel):
    type: Literal["ordinal"]
    minimum: int
    maximum: int
    anchors: dict[int, str]

    @model_validator(mode="after")
    def validate_scale(self):
        if self.minimum != 1 or self.maximum != 5:
            raise ValueError("INTERVIEW-X currently requires a 1-5 scale")

        if set(self.anchors) != {1, 2, 3, 4, 5}:
            raise ValueError("The rating scale must define all five anchors")

        return self


class RubricDimension(RubricModel):
    id: str
    description: str
    applicability: str
    anchors: dict[int, str]

    @model_validator(mode="after")
    def validate_anchors(self):
        if set(self.anchors) != {1, 2, 3, 4, 5}:
            raise ValueError(f"Dimension '{self.id}' must have five scoring anchors")
        return self


class OverallQualityLabels(RubricModel):
    method: Literal["holistic_judgment"]
    arithmetic_average_allowed: Literal[False]
    labels: dict[str, str]
    safeguards: list[str] = Field(min_length=1)


class ResearchReference(RubricModel):
    id: str
    citation: str
    doi: str | None = None
    url: HttpUrl | None = None


class AnswerRubric(RubricModel):
    rubric_id: str
    rubric_version: str
    status: Literal["draft", "pilot", "approved"]

    design_principles: list[str] = Field(min_length=1)
    rating_scale: RatingScale
    dimension_applicability: dict[str, Any]

    dimensions: list[RubricDimension] = Field(min_length=1)
    overall_quality_labels: OverallQualityLabels

    evidence_annotation: dict[str, Any]
    reviewer_protocol: list[str] = Field(min_length=1)
    agreement_analysis: dict[str, Any]
    fairness_and_language: list[str] = Field(min_length=1)
    prohibited_uses: list[str] = Field(min_length=1)

    research_references: list[ResearchReference] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_rubric_integrity(self):
        ids = [dimension.id for dimension in self.dimensions]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate rubric dimension IDs")

        expected_labels = {
            "inadequate",
            "weak",
            "acceptable",
            "strong",
            "exceptional",
        }

        if set(self.overall_quality_labels.labels) != expected_labels:
            raise ValueError("Overall labels must define all five quality categories")

        return self


def validate_rubric_against_taxonomy(
    rubric: AnswerRubric,
    taxonomy,
) -> None:
    """Ensure rubric dimensions match the canonical taxonomy."""

    rubric_ids = {dimension.id for dimension in rubric.dimensions}
    taxonomy_ids = set(taxonomy.answer_evaluation_dimensions)

    if rubric_ids != taxonomy_ids:
        missing = taxonomy_ids - rubric_ids
        unexpected = rubric_ids - taxonomy_ids

        raise ValueError(
            f"Rubric/taxonomy mismatch. Missing={sorted(missing)}, "
            f"Unexpected={sorted(unexpected)}"
        )


def validate_evaluation_against_rubric(
    evaluation: AnswerEvaluationRecord,
    rubric: AnswerRubric,
) -> None:
    """Reject evaluations that do not follow the selected rubric version."""

    if evaluation.rubric_version != rubric.rubric_version:
        raise ValueError("Evaluation rubric_version does not match the loaded rubric")

    known_dimensions = {dimension.id for dimension in rubric.dimensions}

    supplied_dimensions = {item.dimension_id for item in evaluation.dimension_scores}

    unknown = supplied_dimensions - known_dimensions
    missing = known_dimensions - supplied_dimensions

    if unknown:
        raise ValueError(f"Unknown evaluation dimensions: {sorted(unknown)}")

    if missing:
        raise ValueError(
            f"Missing evaluation dimensions: {sorted(missing)}. "
            "Each dimension must be scored or marked not_applicable."
        )

    known_labels = set(rubric.overall_quality_labels.labels)
    if evaluation.overall_quality_label not in known_labels:
        raise ValueError("Unknown overall quality label")
