"""Validated models for the INTERVIEW-X taxonomy and regional profiles."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, model_validator

Slug = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z][a-z0-9_]*$"),
]
NonEmptyText = Annotated[str, StringConstraints(min_length=1)]
Version = Annotated[str, StringConstraints(pattern=r"^\d+\.\d+\.\d+$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PsychologyMapping(StrictModel):
    status_default: Literal["theory_informed_not_psychometrically_validated"]
    required_fields: list[Slug] = Field(min_length=1)
    prohibited_inferences: list[Slug] = Field(min_length=1)


class Provenance(StrictModel):
    source_types: list[Slug] = Field(min_length=1)
    review_statuses: list[Slug] = Field(min_length=1)
    required_fields: list[Slug] = Field(min_length=1)


class Conversation(StrictModel):
    turn_types: list[Slug] = Field(min_length=1)
    transition_types: list[Slug] = Field(min_length=1)


class InterviewTaxonomy(StrictModel):
    taxonomy_id: Slug
    taxonomy_version: Version
    status: Literal["draft", "review", "published"]
    language: NonEmptyText

    design_principles: list[NonEmptyText] = Field(min_length=1)
    question_formats: list[Slug] = Field(min_length=1)
    question_intents: list[Slug] = Field(min_length=1)
    job_families: list[Slug] = Field(min_length=1)
    seniority_levels: list[Slug] = Field(min_length=1)
    difficulty_levels: dict[Slug, NonEmptyText]
    competency_families: dict[Slug, list[Slug]]
    evidence_types: list[Slug] = Field(min_length=1)
    follow_up_intents: list[Slug] = Field(min_length=1)
    answer_evaluation_dimensions: list[Slug] = Field(min_length=1)
    answer_quality_labels: list[Slug] = Field(min_length=1)

    psychology_mapping: PsychologyMapping
    provenance: Provenance
    conversation: Conversation

    @model_validator(mode="after")
    def validate_taxonomy_integrity(self):
        list_fields = (
            "question_formats",
            "question_intents",
            "job_families",
            "seniority_levels",
            "evidence_types",
            "follow_up_intents",
            "answer_evaluation_dimensions",
            "answer_quality_labels",
        )

        for field_name in list_fields:
            values = getattr(self, field_name)
            if len(values) != len(set(values)):
                raise ValueError(f"Duplicate identifiers in {field_name}")

        all_competencies = []

        for family, competencies in self.competency_families.items():
            if not competencies:
                raise ValueError(
                    f"Competency family '{family}' cannot be empty"
                )

            if len(competencies) != len(set(competencies)):
                raise ValueError(
                    f"Duplicate competency in family '{family}'"
                )

            all_competencies.extend(competencies)

        if len(all_competencies) != len(set(all_competencies)):
            raise ValueError(
                "A competency identifier cannot belong to multiple families"
            )

        if len(self.difficulty_levels) < 2:
            raise ValueError("At least two difficulty levels are required")

        return self


class Country(StrictModel):
    name: NonEmptyText
    iso_alpha2: Annotated[
        str,
        StringConstraints(pattern=r"^[A-Z]{2}$"),
    ]
    primary_scope: Literal["national"]
    subnational_units: list[Slug]


class QualificationLevels(StrictModel):
    minimum: int = Field(ge=1, le=8)
    maximum: int = Field(ge=1, le=8)

    @model_validator(mode="after")
    def validate_range(self):
        if self.minimum > self.maximum:
            raise ValueError("Minimum qualification level exceeds maximum")
        return self


class QualificationFramework(StrictModel):
    name: NonEmptyText
    abbreviation: NonEmptyText
    authority: NonEmptyText
    levels: QualificationLevels
    descriptors: list[Slug] = Field(min_length=1)
    learning_pathways: list[Slug] = Field(min_length=1)
    recognition_of_prior_learning: bool


class OccupationalStandards(StrictModel):
    framework: NonEmptyText
    abbreviation: NonEmptyText
    related_qualification_structure: NonEmptyText
    mapping: list[Slug] = Field(min_length=1)


class QualificationRegistry(StrictModel):
    name: NonEmptyText
    current_portal: HttpUrl


class LanguageContext(StrictModel):
    initial_language: Annotated[
        str,
        StringConstraints(pattern=r"^[a-z]{2,3}$"),
    ]
    multilingual_ready: bool
    future_language_support: list[
        Annotated[str, StringConstraints(pattern=r"^[a-z]{2,3}$")]
    ]
    safeguards: list[NonEmptyText] = Field(min_length=1)


class AccessibilityAndFairness(StrictModel):
    principles: list[Slug] = Field(min_length=1)
    prohibited_shortcuts: list[Slug] = Field(min_length=1)


class OfficialReference(StrictModel):
    name: NonEmptyText
    authority: NonEmptyText
    url: HttpUrl


class AnnotationPolicy(StrictModel):
    country_context_is_not_a_personality_label: bool
    qualifications_do_not_replace_skill_evidence: bool
    all_external_framework_versions_must_be_recorded: bool
    verify_framework_status_before_release: bool


class IndiaRegionalProfile(StrictModel):
    profile_id: Literal["india"]
    profile_version: Version
    status: Literal["draft", "review", "published"]

    country: Country
    qualification_framework: QualificationFramework
    occupational_standards: OccupationalStandards
    qualification_registry: QualificationRegistry

    employment_contexts: list[Slug] = Field(min_length=1)
    education_and_experience_pathways: list[Slug] = Field(min_length=1)
    industry_sectors: list[Slug] = Field(min_length=1)

    language_context: LanguageContext
    accessibility_and_fairness: AccessibilityAndFairness
    official_references: list[OfficialReference] = Field(min_length=1)
    annotation_policy: AnnotationPolicy

    @model_validator(mode="after")
    def validate_india_profile(self):
        if self.country.iso_alpha2 != "IN":
            raise ValueError("India profile must use ISO country code IN")

        if (
            self.qualification_framework.abbreviation == "NSQF"
            and (
                self.qualification_framework.levels.minimum != 1
                or self.qualification_framework.levels.maximum != 8
            )
        ):
            raise ValueError("The configured NSQF range must be levels 1 to 8")

        return self
