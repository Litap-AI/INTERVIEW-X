# Model Evaluation Package: 120 Answer Variants

**Rubric:** INTERVIEW-X answer rubric 0.1.0\
**Records:** 120\
**Status:** Model-generated, unreviewed silver evaluations

## Scope

This package evaluates the 120 AI-generated answer variants against their
corresponding pilot questions. The original 40 pilot-answer evaluations are
not included and are not modified.

## Independence and limitations

The same GPT-6-based assistant authored the synthetic answer variants and
designed this provisional evaluation pass. This is not independent model
replication, independent expert judgment, or human annotation. Correlated
errors are possible.

For reproducibility, the draft dimension scores and holistic labels were
assigned through deterministic, answer-text feature rules designed around
rubric 0.1.0. They are therefore heuristic-assisted model silver labels,
not the output of a second, independent model review. Evidence spans were
selected by deterministic cue-assisted sentence matching. Human review is
required before using the labels or evidence annotations in research claims.

The design-profile sidecar files were not read during evaluation generation,
and no design-profile labels are included in the evaluation records. This
does not provide an unbiased comparison between construction profiles and
evaluation labels. The package must not be presented as ground truth,
criterion validity, psychometric validation, or hiring suitability evidence.

## Evidence spans

Evidence types follow the source question's `expected_evidence_types`.
Spans use Unicode code-point offsets with inclusive start and exclusive end.
The span extraction pass selects candidate sentences using category-specific
text cues. Offset bounds were checked against the exact answer text, but
semantic accuracy and span sufficiency have not been independently reviewed.
Human reviewers should verify each evidence span and missing/partial status.

## Rubric dimensions

All ten canonical dimensions are represented in every evaluation. Conditional
dimensions are explicitly set to `not_applicable` with a null score when the
question does not elicit them. Applicable dimensions use the rubric's
1-5 ordinal scale. Overall labels are holistic judgments and are not
calculated as an arithmetic mean.

## Safe use

- Treat these records as provisional model-generated silver labels.
- Keep them separate from the human-reviewer packets and human annotations.
- Do not use them as automated hiring suitability decisions or candidate rankings.
- Do not infer personality, mental health, or psychological diagnosis.
- Do not treat confidence values as calibrated probabilities.
- Preserve original answer text and offsets if any text is edited.
