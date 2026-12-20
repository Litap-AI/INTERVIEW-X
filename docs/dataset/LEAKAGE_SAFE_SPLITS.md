# INTERVIEW-X Leakage-Safe Dataset Splits

**Version:** 0.1.0\
**Status:** Development specification\
**Default seed:** `20261220`\
**Default proportions:** 70% train, 15% validation, 15% test

## 1. Unit of splitting

The split unit is the **question/scenario group**, not an individual answer.

By default, `group_id = question_id`. Every answer and every evaluation linked
to that question inherits the question's split. This keeps multiple answer
quality variants for the same question in one partition.

When multiple question IDs represent the same underlying scenario, prompt
template, or near-duplicate task, they should share a group ID using an optional
`group_overrides.csv` file:

```csv
question_id,group_id
11111111-1111-4111-8111-111111111111,scenario_family_001
22222222-2222-4222-8222-222222222222,scenario_family_001
```

Do not rely only on exact question text to identify related scenarios. Review
the scenario, role context, and intended evidence before merging groups.

## 2. Stratification and determinism

Groups are stratified by `question_format`. Each stratum is allocated
independently using the requested ratios and a deterministic hash order derived
from the seed and group ID. This avoids dependence on machine-specific
iteration order.

For strata with at least three groups, the allocator attempts to retain at least
one group in each split. Small strata may not populate all three partitions.
The split manifest records actual counts; requested ratios are not a promise
that every small dataset can achieve them exactly.

The first version does not stratify by quality label. This avoids treating
single-model silver labels as unquestioned ground truth and prevents fragile
allocations when multiple labels are present within a scenario group. Review
label distribution after splitting.

## 3. Provenance and benchmark safeguards

The current 40-answer pilot has single-model, unreviewed silver evaluations.
A split of these records is for pipeline diagnostics only.

It is not an independently labelled benchmark and must not be used to claim
human-validated model performance, psychometric validity, or generalisation.

A defensible held-out benchmark requires:
- independent human reference annotations or a clearly justified external
  reference standard;
- documented reviewer training and adjudication where appropriate;
- no model-generated answers or model labels represented as human truth;
- a frozen test set not used for model selection or prompt tuning.

## 4. Inputs and outputs

Inputs:
- `questions.jsonl`
- `answers.jsonl`
- consolidated `evaluations.jsonl` (one or more evaluation records per answer
  are supported)
- optional `group_overrides.csv`

Outputs:
- `split_assignments.csv`
- `split_manifest.json`
- `train/{questions,answers,evaluations}.jsonl`
- `validation/{questions,answers,evaluations}.jsonl`
- `test/{questions,answers,evaluations}.jsonl`

The split manifest includes source SHA-256 checksums, seed, requested ratios,
group policy, counts by partition, question-format distribution, and evaluation
label distribution.

## 5. Create the current pilot diagnostic split

From the repository root:

```bash
uv run python scripts/create_dataset_splits.py \
  --questions data/pilot/INTERVIEW-X-HA-001/questions.jsonl \
  --answers data/pilot/INTERVIEW-X-HA-001/answers.jsonl \
  --evaluations data/pilot/INTERVIEW-X-HA-001/ai_evaluations/CONSOLIDATED-MODEL-SILVER-001/ai_evaluations_model_silver_40.jsonl \
  --output data/processed/splits/INTERVIEW-X-HA-001 \
  --seed 20261220
```

The output is intentionally written under `data/processed/`, which is ignored
by the repository's current `.gitignore` rules.

## 6. Future augmentation policy

When additional answer variants are created:
1. Preserve the original question ID when the variant answers the same question.
2. Assign a new answer ID for every distinct answer.
3. Create a separate evaluation record for each evaluated answer.
4. Keep all variants in the same question/scenario group.
5. Preserve generation method, model, prompt-template version, and review status.
6. Keep intended generation-quality targets separate from evaluator-produced
   labels; never silently treat a target label as a reference annotation.
7. Rebuild splits only after the dataset snapshot is frozen and validated.

## 7. Current limitations

- The 40-question pilot is small.
- Its model-produced labels currently cover only `strong` and `acceptable`.
- Question-format stratification does not guarantee balance by every job family,
  industry, seniority level, language, or quality label.
- Automated grouping cannot reliably detect every semantic near-duplicate.
- Human-reviewed reference labels are not available for this pilot.
