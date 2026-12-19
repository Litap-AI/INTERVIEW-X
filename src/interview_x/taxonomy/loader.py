"""Load and validate INTERVIEW-X taxonomy YAML files."""

from pathlib import Path

import yaml
from pydantic import BaseModel

from interview_x.schemas.taxonomy import (
    IndiaRegionalProfile,
    InterviewTaxonomy,
)


def load_yaml_model[ModelType: BaseModel](
    path: Path, model: type[ModelType]
) -> ModelType:
    if not path.is_file():
        raise FileNotFoundError(f"Taxonomy file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    if not isinstance(data, dict):
        raise TypeError(f"Expected a YAML mapping in {path}")

    return model.model_validate(data)


def load_taxonomy_files(
    repository_root: Path,
) -> tuple[InterviewTaxonomy, IndiaRegionalProfile]:
    taxonomy = load_yaml_model(
        repository_root / "taxonomy" / "interview_taxonomy.yaml",
        InterviewTaxonomy,
    )

    india_profile = load_yaml_model(
        repository_root / "taxonomy" / "regions" / "india.yaml",
        IndiaRegionalProfile,
    )

    return taxonomy, india_profile
