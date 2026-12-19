"""Load the canonical INTERVIEW-X answer-evaluation rubric."""

from pathlib import Path

import yaml

from interview_x.schemas.rubric import (
    AnswerRubric,
    validate_rubric_against_taxonomy,
)
from interview_x.taxonomy.loader import load_taxonomy_files


def load_answer_rubric(repository_root: Path) -> AnswerRubric:
    path = repository_root / "taxonomy" / "answer_rubric.yaml"

    if not path.is_file():
        raise FileNotFoundError(f"Rubric not found: {path}")

    with path.open(encoding="utf-8") as file:
        data = yaml.safe_load(file)

    rubric = AnswerRubric.model_validate(data)
    taxonomy, _india = load_taxonomy_files(repository_root)

    validate_rubric_against_taxonomy(rubric, taxonomy)

    return rubric
