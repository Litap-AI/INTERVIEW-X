# INTERVIEW-X Pilot AI Evaluation Consolidation and Audit

**Artifact version:** 0.1.0\
**Pilot:** INTERVIEW-X-HA-001\
**Evaluation records:** 40\
**Date:** 20 December 2026\
**Rubric:** 0.1.0

## Executive summary

The five AI evaluation batches have been combined into one schema-preserving JSONL file. The merged set contains 40 unique answer evaluations covering all five pilot categories. Structural integrity checks found no duplicate evaluation, answer, or question identifiers; every evaluation contains the full set of ten rubric dimensions.

- Overall labels: **30 Strong (75.0%)**, **10 Acceptable (25.0%)**, and **0 Weak, 0 Inadequate, 0 Exceptional**.
- Evaluation provenance: **40 model evaluations**, all identified as `openai:gpt-6`.
- Review state: **40 unreviewed**. No human or expert-reviewed labels are included.
- Model confidence field: mean **0.892**, range **0.82–0.94**. These are model-reported values and are not calibrated probabilities.

## Batch coverage and label distribution

| Batch | Category | Cases | Strong | Acceptable | Weak | Inadequate | Exceptional | Mean confidence |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| AI-EVAL-BATCH-001 | Behavioural / Past Experience | 8 | 5 | 3 | 0 | 0 | 0 | 0.846 |
| AI-EVAL-BATCH-002 | Situational / Hypothetical | 8 | 6 | 2 | 0 | 0 | 0 | 0.900 |
| AI-EVAL-BATCH-003 | Technical / Domain Knowledge | 8 | 7 | 1 | 0 | 0 | 0 | 0.904 |
| AI-EVAL-BATCH-004 | Case / Problem-Solving | 8 | 7 | 1 | 0 | 0 | 0 | 0.900 |
| AI-EVAL-BATCH-005 | Motivation / Reflection | 8 | 5 | 3 | 0 | 0 | 0 | 0.911 |

## Cross-batch integrity

| Check | Result |
|---|---:|
| Evaluation records | 40 / 40 |
| Unique evaluation IDs | 40 / 40 |
| Unique answer IDs | 40 / 40 |
| Unique question IDs | 40 / 40 |
| Rubric version 0.1.0 | 40 / 40 |
| Model provenance `openai:gpt-6` | 40 / 40 |
| `review_status=unreviewed` | 40 / 40 |
| Ten unique rubric dimensions per evaluation | 40 / 40 |
| Dimension rationales meet minimum length | Passed |
| Dimension score / applicability combinations | Passed |
| Evidence status / span-shape checks | Passed |

The five batches had already been validated individually by the user using the local Pydantic schema, rubric, answer-reference, and evidence-offset checks. This consolidation adds cross-batch uniqueness, completeness, and structural checks. It does not replace re-running the consolidated-file validation in the local repository.

## Dimension coverage

| Dimension | Scored | Not applicable | Mean ordinal score* |
|---|---:|---:|---:|
| communication_clarity | 40 | 0 | 4.1 |
| contribution_clarity | 10 | 30 | 4.0 |
| domain_accuracy | 24 | 16 | 4.04 |
| ethical_judgment | 8 | 32 | 4.75 |
| evidence_quality | 40 | 0 | 3.8 |
| outcome_and_impact | 16 | 24 | 3.56 |
| reasoning_quality | 40 | 0 | 4.05 |
| reflection_and_learning | 16 | 24 | 3.56 |
| relevance | 40 | 0 | 4.38 |
| specificity | 40 | 0 | 3.85 |

*The mean values above are descriptive summaries of ordinal dimension ratings only. They should not be interpreted as interval-scale measurements or combined into an overall score. The project rubric explicitly prohibits arithmetic averaging for the overall quality label.*

## Evidence annotations

- Total evidence annotations: **168**.
- Present: **157**; partial: **9**; missing: **2**.
- Every present/partial item has a positive, non-null span. Missing items have no span.
- Evidence item type counts:
  - `action_taken`: 32
  - `constraints_and_tradeoffs`: 16
  - `learning`: 8
  - `measurable_result`: 8
  - `outcome`: 24
  - `personal_contribution`: 8
  - `reasoning`: 32
  - `reflection`: 16
  - `situation_context`: 8
  - `stakeholders`: 8
  - `task_or_objective`: 8

## Interpretation and limitations

### 1. Strong-label concentration

The 75% Strong and 25% Acceptable split is highly concentrated in the upper two labels. No Weak, Inadequate, or Exceptional labels occur. This should be treated as a property of this synthetic pilot answer set and its single-model evaluation process, not as evidence that the rubric naturally produces this distribution or that the model can reliably distinguish all five levels.

### 2. Model-only silver labels

All 40 evaluations come from one model identity and are marked unreviewed. They are development annotations only. They must not be described as human annotations, gold-standard ground truth, independent consensus, or adjudicated ratings. No inter-rater reliability statistic can be computed from these records.

### 3. Confidence is not calibrated

The `confidence` field is a model-reported assessment value. Without calibration against independent human judgments, it must not be interpreted as a probability of correctness or used as a quality weight.

### 4. No psychometric or hiring validity claim

The set does not establish criterion validity, construct validity, cross-language validity, predictive validity, or suitability for hiring decisions. The project charter and rubric restrictions remain in force.

### 5. Synthetic-answer limitations

The 40 answers are synthetic. The current sample may be too polished and compact to stress-test the full response-quality range, ambiguity, incomplete evidence, contradictory statements, or realistic variation in language and answer length.

## Recommended next development steps

1. **Freeze this pilot snapshot.** Keep the five source batches immutable and store this consolidated file as a versioned derived artifact.
2. **Expand answer-quality diversity.** Create clearly provenance-labelled synthetic variants for a balanced range of answer quality, including weak and incomplete responses. Do not rewrite or downgrade the current answers to force label balance.
3. **Create leakage-safe dataset splits.** Split by question/scenario family and template lineage, not by randomly distributing near-duplicate answers across train and test.
4. **Add independent human review when available.** Keep reviewer ratings separately from model labels. Use adjudication only after independent ratings are preserved.
5. **Run fairness and consistency audits.** Examine label distribution by question category, role family, seniority, language, and employment context once the dataset is sufficiently populated.
6. **Benchmark evaluator behaviour.** Test whether model evaluation changes with irrelevant verbosity, answer length, dialect/grammar, and paraphrase while preserving substantive evidence.

## Artifact contents

- `ai_evaluations_model_silver_40.jsonl`: 40 schema-preserving evaluation records.
- `ai_evaluations_model_silver_40_summary.csv`: case-level index and labels.
- `batch_distribution.csv`: category-level distribution.
- `manifest.json`: provenance, file inventory, and integrity summary.
- `PILOT_AI_EVALUATION_AUDIT.md`: this audit report.

## Release note

This is a consolidated **development-only silver-label snapshot**. Preserve original human reviewer packets as blank templates. Do not merge model labels into the human-review columns or present the model labels as human validation.
