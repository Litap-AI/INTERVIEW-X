"""Integrate the five validated answer-variant batches without modifying the pilot.

Run from the INTERVIEW-X repository root:
    uv run python scripts/integrate_answer_variants.py

Output:
    data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/
        answers_expanded_160.jsonl
        variant_design_metadata_120.csv
        manifest.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from interview_x.schemas.records import AnswerRecord, QuestionRecord


BATCHES = {
    1: {
        "folder": "ANSWER-VARIANTS-BATCH-001",
        "jsonl": "answer_variants_batch_001.jsonl",
        "csv": "answer_variant_design_metadata_batch_001.csv",
        "question_format": "behavioral_past",
    },
    2: {
        "folder": "ANSWER-VARIANTS-BATCH-002",
        "jsonl": "answer_variants_batch_002.jsonl",
        "csv": "answer_variant_design_metadata_batch_002.csv",
        "question_format": "situational_hypothetical",
    },
    3: {
        "folder": "ANSWER-VARIANTS-BATCH-003",
        "jsonl": "answer_variants_batch_003.jsonl",
        "csv": "answer_variant_design_metadata_batch_003.csv",
        "question_format": "knowledge_explanation",
    },
    4: {
        "folder": "ANSWER-VARIANTS-BATCH-004",
        "jsonl": "answer_variants_batch_004.jsonl",
        "csv": "answer_variant_design_metadata_batch_004.csv",
        "question_format": "case_problem_solving",
    },
    5: {
        "folder": "ANSWER-VARIANTS-BATCH-005",
        "jsonl": "answer_variants_batch_005.jsonl",
        "csv": "answer_variant_design_metadata_batch_005.csv",
        "question_format": "reflective_learning",
    },
}

PROFILE_ORDER = {"inadequate": 0, "weak": 1, "exceptional": 2}
EXPECTED_PROFILES = {"inadequate": 8, "weak": 8, "exceptional": 8}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path, model):
    records = []
    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                records.append(model.model_validate_json(line))
            except Exception as exc:
                raise ValueError(f"{path}:{line_number}: {exc}") from exc
    return records


def write_jsonl(path: Path, records: list[AnswerRecord]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            file.write(
                json.dumps(
                    record.model_dump(mode="json"),
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                + "\n"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pilot",
        type=Path,
        default=Path("data/pilot/INTERVIEW-X-HA-001"),
    )
    parser.add_argument(
        "--batch-root",
        type=Path,
        default=Path("data/interim/answer_variants"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001"
        ),
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace only the integration output directory if it already exists.",
    )
    args = parser.parse_args()

    questions_path = args.pilot / "questions.jsonl"
    original_answers_path = args.pilot / "answers.jsonl"
    if not questions_path.is_file() or not original_answers_path.is_file():
        raise FileNotFoundError("Pilot questions.jsonl or answers.jsonl is missing.")

    questions = read_jsonl(questions_path, QuestionRecord)
    original_answers = read_jsonl(original_answers_path, AnswerRecord)
    question_by_id = {str(q.question_id): q for q in questions}
    if len(questions) != 40 or len(question_by_id) != 40:
        raise ValueError("Expected exactly 40 unique pilot questions.")
    if len(original_answers) != 40:
        raise ValueError("Expected exactly 40 original pilot answers.")

    original_ids = [str(a.answer_id) for a in original_answers]
    if len(set(original_ids)) != 40:
        raise ValueError("Original pilot answer IDs are not unique.")

    original_by_question = defaultdict(list)
    for answer in original_answers:
        qid = str(answer.question_id)
        if qid not in question_by_id:
            raise ValueError(f"Original answer references unknown question: {qid}")
        original_by_question[qid].append(answer)
    if any(len(items) != 1 for items in original_by_question.values()):
        raise ValueError("Expected exactly one original answer per pilot question.")
    if set(original_by_question) != set(question_by_id):
        raise ValueError("Original answers do not cover all 40 pilot questions.")

    all_variants = []
    all_metadata = []
    batch_question_ids = set()
    batch_source_hashes = {}

    for batch_number, spec in BATCHES.items():
        folder = args.batch_root / spec["folder"]
        jsonl_path = folder / spec["jsonl"]
        csv_path = folder / spec["csv"]
        if not jsonl_path.is_file() or not csv_path.is_file():
            raise FileNotFoundError(
                f"Batch {batch_number} files missing. Expected {jsonl_path} and {csv_path}"
            )

        variants = read_jsonl(jsonl_path, AnswerRecord)
        with csv_path.open(encoding="utf-8", newline="") as file:
            metadata = list(csv.DictReader(file))

        if len(variants) != 24 or len(metadata) != 24:
            raise ValueError(f"Batch {batch_number}: expected 24 answers and 24 metadata rows.")

        metadata_by_answer = {row["answer_id"]: row for row in metadata}
        if len(metadata_by_answer) != 24:
            raise ValueError(f"Batch {batch_number}: duplicate answer IDs in metadata.")

        per_question = defaultdict(list)
        profile_counts = Counter()

        for answer in variants:
            answer_id = str(answer.answer_id)
            qid = str(answer.question_id)
            if qid not in question_by_id:
                raise ValueError(f"Batch {batch_number}: unknown question ID {qid}")
            if question_by_id[qid].question_format != spec["question_format"]:
                raise ValueError(
                    f"Batch {batch_number}: question format mismatch for {qid}"
                )

            provenance = answer.provenance
            if (
                provenance.origin_type != "ai_generated"
                or provenance.generation_method != "model_generated"
                or provenance.model_id != "openai:gpt-6"
                or provenance.model_revision != "gpt-6"
                or provenance.prompt_template_version != "answer-variants-0.1.0"
                or provenance.review_status != "unreviewed"
            ):
                raise ValueError(f"Batch {batch_number}: unexpected provenance on {answer_id}")

            row = metadata_by_answer.get(answer_id)
            if row is None:
                raise ValueError(f"Batch {batch_number}: no metadata row for {answer_id}")
            if row["question_id"] != qid:
                raise ValueError(f"Batch {batch_number}: metadata question mismatch for {answer_id}")
            profile = row["design_profile"]
            if profile not in PROFILE_ORDER:
                raise ValueError(f"Batch {batch_number}: unsupported design profile {profile}")
            if row["is_reference_label"].lower() != "false":
                raise ValueError(f"Batch {batch_number}: design profile marked as reference label")
            if row["review_status"] != "unreviewed":
                raise ValueError(f"Batch {batch_number}: unexpected review status")
            if row["generation_method"] != "model_generated":
                raise ValueError(f"Batch {batch_number}: metadata generation method mismatch")

            per_question[qid].append(answer)
            profile_counts[profile] += 1
            all_metadata.append({
                "batch_id": f"ANSWER-VARIANTS-BATCH-{batch_number:03d}",
                **row,
            })

        if len(per_question) != 8 or any(len(items) != 3 for items in per_question.values()):
            raise ValueError(f"Batch {batch_number}: expected 3 variants for each of 8 questions.")
        if dict(profile_counts) != EXPECTED_PROFILES:
            raise ValueError(f"Batch {batch_number}: unexpected profile counts {dict(profile_counts)}")

        overlap = batch_question_ids.intersection(per_question)
        if overlap:
            raise ValueError(
                f"Questions appear in more than one batch: {sorted(overlap)}"
            )
        batch_question_ids.update(per_question)
        all_variants.extend(variants)
        batch_source_hashes[f"batch_{batch_number:03d}_answers_sha256"] = sha256_file(jsonl_path)
        batch_source_hashes[f"batch_{batch_number:03d}_metadata_sha256"] = sha256_file(csv_path)

    if len(all_variants) != 120:
        raise ValueError(f"Expected 120 variants, found {len(all_variants)}.")
    if batch_question_ids != set(question_by_id):
        missing = sorted(set(question_by_id) - batch_question_ids)
        extra = sorted(batch_question_ids - set(question_by_id))
        raise ValueError(f"Batch coverage mismatch. Missing={missing}; extra={extra}")

    combined_ids = original_ids + [str(a.answer_id) for a in all_variants]
    if len(set(combined_ids)) != 160:
        raise ValueError("Duplicate answer IDs across original answers and generated variants.")

    for answer in all_variants:
        if answer.language != question_by_id[str(answer.question_id)].language:
            raise ValueError(f"Language mismatch for answer {answer.answer_id}")

    metadata_by_answer = {row["answer_id"]: row for row in all_metadata}
    question_order = {str(q.question_id): index for index, q in enumerate(questions)}
    all_variants.sort(
        key=lambda answer: (
            question_order[str(answer.question_id)],
            PROFILE_ORDER[metadata_by_answer[str(answer.answer_id)]["design_profile"]],
        )
    )

    expanded_answers = []
    for question in questions:
        qid = str(question.question_id)
        expanded_answers.extend(original_by_question[qid])
        expanded_answers.extend(
            answer for answer in all_variants if str(answer.question_id) == qid
        )
    if len(expanded_answers) != 160:
        raise ValueError("Internal integration error: expanded answer count is not 160.")

    output = args.output
    if output.exists():
        if not args.overwrite:
            raise FileExistsError(
                f"{output} already exists. Inspect it, or rerun with --overwrite to replace this output only."
            )
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=False)

    answers_out = output / "answers_expanded_160.jsonl"
    metadata_out = output / "variant_design_metadata_120.csv"
    manifest_out = output / "manifest.json"

    write_jsonl(answers_out, expanded_answers)
    metadata_fields = list(all_metadata[0].keys())
    with metadata_out.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=metadata_fields)
        writer.writeheader()
        writer.writerows(all_metadata)

    # Read back from disk and validate the exact deliverables.
    reloaded = read_jsonl(answers_out, AnswerRecord)
    if len(reloaded) != 160:
        raise ValueError("Output read-back failed: expected 160 records.")
    if len({str(a.answer_id) for a in reloaded}) != 160:
        raise ValueError("Output read-back failed: duplicate IDs.")
    reloaded_original_ids = {str(a.answer_id) for a in reloaded if str(a.answer_id) in set(original_ids)}
    if reloaded_original_ids != set(original_ids):
        raise ValueError("Output read-back failed: an original answer is missing.")

    manifest = {
        "dataset": "INTERVIEW-X",
        "pilot_id": "INTERVIEW-X-HA-001",
        "integration_id": "INTEGRATED-ANSWER-VARIANTS-001",
        "schema_version": "0.1.0",
        "status": "integrated_unreviewed_synthetic_expansion",
        "source_records": {
            "original_answers": 40,
            "generated_variants": 120,
            "combined_answers": 160,
            "questions": 40,
        },
        "per_question": {
            "questions_with_one_original_answer": 40,
            "generated_variants_per_question": 3,
            "combined_answers_per_question": 4,
        },
        "generated_profile_counts": dict(Counter(
            row["design_profile"] for row in all_metadata
        )),
        "generated_answers_provenance": {
            "origin_type": "ai_generated",
            "generation_method": "model_generated",
            "model_id": "openai:gpt-6",
            "model_revision": "gpt-6",
            "prompt_template_version": "answer-variants-0.1.0",
            "review_status": "unreviewed",
        },
        "profile_semantics": (
            "design_profile is construction metadata, not a gold label, "
            "reference label, or evaluator-produced score."
        ),
        "evaluations_included": False,
        "split_assignments_included": False,
        "original_pilot_files_modified": False,
        "source_hashes": {
            "pilot_questions_sha256": sha256_file(questions_path),
            "pilot_original_answers_sha256": sha256_file(original_answers_path),
            **batch_source_hashes,
        },
        "output_hashes": {
            "answers_expanded_160_sha256": sha256_file(answers_out),
            "variant_design_metadata_120_sha256": sha256_file(metadata_out),
        },
        "validation": {
            "pydantic_schema": "passed",
            "question_references": "passed",
            "metadata_links": "passed",
            "provenance": "passed",
            "unique_answer_ids": "passed",
            "original_answer_preservation": "passed",
            "batch_coverage": "passed",
            "profile_balance": "passed",
        },
        "files": [
            "answers_expanded_160.jsonl",
            "variant_design_metadata_120.csv",
            "manifest.json",
        ],
    }
    manifest_out.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("ANSWER VARIANT INTEGRATION PASSED")
    print("Original answers preserved:", 40)
    print("Generated variants integrated:", 120)
    print("Combined answer records:", 160)
    print("Unique answer IDs: 160")
    print("Question references: passed")
    print("Pydantic schema: passed")
    print("Batch coverage: 8 questions x 5 batches")
    print("Generated profile distribution:", manifest["generated_profile_counts"])
    print("AI provenance: passed")
    print("Metadata links: passed")
    print("Original pilot files modified: no")
    print("Evaluations included: no")
    print("Split assignments included: no")
    print("Output:", output)


if __name__ == "__main__":
    main()
