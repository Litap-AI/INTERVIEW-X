from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from interview_x.schemas.taxonomy import (
    IndiaRegionalProfile,
    InterviewTaxonomy,
)
from interview_x.taxonomy.loader import load_taxonomy_files

ROOT = Path(__file__).resolve().parents[2]


def read_yaml(relative_path: str) -> dict:
    with (ROOT / relative_path).open(encoding="utf-8") as file:
        return yaml.safe_load(file)


def test_both_taxonomy_files_load():
    taxonomy, india = load_taxonomy_files(ROOT)

    assert taxonomy.taxonomy_id == "interview_x_core"
    assert india.country.iso_alpha2 == "IN"


def test_taxonomy_has_unique_question_formats():
    data = read_yaml("taxonomy/interview_taxonomy.yaml")
    data["question_formats"].append(data["question_formats"][0])

    with pytest.raises(ValidationError, match="Duplicate identifiers"):
        InterviewTaxonomy.model_validate(data)


def test_taxonomy_rejects_unknown_fields():
    data = read_yaml("taxonomy/interview_taxonomy.yaml")
    data["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        InterviewTaxonomy.model_validate(data)


def test_india_profile_enforces_nsqf_range():
    data = read_yaml("taxonomy/regions/india.yaml")
    data["qualification_framework"]["levels"]["maximum"] = 9

    with pytest.raises(ValidationError):
        IndiaRegionalProfile.model_validate(data)


def test_india_profile_requires_india_country_code():
    data = read_yaml("taxonomy/regions/india.yaml")
    data["country"]["iso_alpha2"] = "US"

    with pytest.raises(ValidationError, match="ISO country code IN"):
        IndiaRegionalProfile.model_validate(data)
