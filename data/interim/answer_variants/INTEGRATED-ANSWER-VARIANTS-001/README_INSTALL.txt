INSTALL: INTERVIEW-X MODEL EVALUATIONS FOR 120 VARIANTS
=========================================================

Prerequisite:
The answer-variant integration has passed and this directory exists:
data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/
with answers_expanded_160.jsonl, variant_design_metadata_120.csv, and manifest.json.

1. Unzip this package in the repository root:
   unzip -o ~/Downloads/INTERVIEW-X_AI_Evaluations_Variants_120_v0.1.0.zip -d .

2. Copy the evaluation outputs into the integrated dataset folder:
   cp -R INTERVIEW-X_AI_Evaluations_Variants_120_v0.1.0/. \
     data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/

   This copies evaluation_manifest.json alongside the existing integration manifest.json;
   it does not overwrite the integration manifest.

3. Run the included validation script:
   uv run python \
     data/interim/answer_variants/INTEGRATED-ANSWER-VARIANTS-001/scripts/validate_variant_evaluations.py

The validator reads the original question file, expanded answer file, and
canonical rubric from your repository. It checks Pydantic schemas, rubric
dimensions, links, evidence offset bounds, model provenance, and coverage of
all 120 generated variants.

The package does not include design-profile labels in evaluation records.
It does not modify the original pilot evaluations or frozen snapshot.
