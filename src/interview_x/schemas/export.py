"""Export public JSON Schema contracts for INTERVIEW-X records."""

import json
from pathlib import Path

from pydantic import BaseModel

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    ConversationTurnRecord,
    QuestionRecord,
)

SCHEMA_MODELS: dict[str, type[BaseModel]] = {
    "question-record": QuestionRecord,
    "answer-record": AnswerRecord,
    "answer-evaluation-record": AnswerEvaluationRecord,
    "conversation-turn-record": ConversationTurnRecord,
}

JSON_SCHEMA_DRAFT = "https://json-schema.org/draft/2020-12/schema"

REPOSITORY_RAW_URL = (
    "https://raw.githubusercontent.com/Litap-AI/INTERVIEW-X/main"
)


def export_json_schemas(output_dir: Path) -> list[Path]:
    """Export all public record models as JSON Schema documents."""
    output_dir.mkdir(parents=True, exist_ok=True)
    exported_paths = []

    for schema_name, model in SCHEMA_MODELS.items():
        filename = f"{schema_name}.schema.json"

        schema = model.model_json_schema(mode="validation")
        schema["$schema"] = JSON_SCHEMA_DRAFT
        schema["$id"] = f"{REPOSITORY_RAW_URL}/schemas/json/{filename}"
        schema["x-interview-x-schema-version"] = "0.1.0"

        output_path = output_dir / filename
        temporary_path = output_path.with_suffix(".json.tmp")

        temporary_path.write_text(
            json.dumps(schema, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary_path.replace(output_path)

        exported_paths.append(output_path)

    return exported_paths
