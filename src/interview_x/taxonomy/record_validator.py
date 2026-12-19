"""Validate question-record labels against the canonical taxonomy."""

from interview_x.schemas.records import QuestionRecord
from interview_x.schemas.taxonomy import InterviewTaxonomy


def validate_question_taxonomy(
    question: QuestionRecord,
    taxonomy: InterviewTaxonomy,
) -> None:
    allowed_competencies = {
        competency
        for values in taxonomy.competency_families.values()
        for competency in values
    }

    checks = {
        "question_format": (
            question.question_format,
            set(taxonomy.question_formats),
        ),
        "job_family": (
            question.job_family,
            set(taxonomy.job_families),
        ),
        "seniority_level": (
            question.seniority_level,
            set(taxonomy.seniority_levels),
        ),
        "difficulty_level": (
            question.difficulty_level,
            set(taxonomy.difficulty_levels),
        ),
    }

    for field_name, (value, allowed) in checks.items():
        if value not in allowed:
            raise ValueError(
                f"Unsupported {field_name}: {value}"
            )

    multi_value_checks = {
        "question_intents": (
            question.question_intents,
            set(taxonomy.question_intents),
        ),
        "competency_ids": (
            question.competency_ids,
            allowed_competencies,
        ),
        "expected_evidence_types": (
            question.expected_evidence_types,
            set(taxonomy.evidence_types),
        ),
    }

    for field_name, (values, allowed) in multi_value_checks.items():
        invalid = set(values) - allowed
        if invalid:
            raise ValueError(
                f"Unsupported {field_name}: {sorted(invalid)}"
            )
