# INTERVIEW-X Human Annotation Reviewer Guide

**Pilot:** INTERVIEW-X-HA-001
**Pilot version:** 0.1.0
**Rubric version:** 0.1.0
**Status:** For independent reviewer annotation
**Language:** English

## 1. Purpose and scope

This guide explains how to independently evaluate the 40 synthetic
question-answer pairs supplied for the INTERVIEW-X human annotation pilot.

The pilot evaluates the usability, clarity, and consistency of the
INTERVIEW-X Answer Evaluation Rubric. It does not establish psychometric
validity, employment suitability, or the ability to predict job performance.

All responses in this pilot are synthetic. They are not statements made by
actual job applicants or employees.

## 2. Independence and confidentiality

Each reviewer receives a separate CSV containing the same 40 cases in a
different order.

Reviewers must:

- Complete all annotations independently.
- Not discuss individual cases or ratings with the other reviewer before
  both independent packets have been submitted.
- Not attempt to identify an answer's author or generation source.
- Not change the original question or answer text.
- Not share the packet outside the agreed research team.
- Preserve all 40 records when returning the completed file.

Disagreements are useful research data. Do not change an annotation to match
another reviewer's opinion. Reviewer identity is managed separately by the
pilot coordinator; do not add personal names or contact details to the CSV.

## 3. Evaluation unit and context

The evaluation unit is:

**Question + relevant job context + answer + applicable rubric dimensions.**

Read the complete question and relevant context before evaluating the answer.
Consider the supplied job family, role, seniority, industry, employment
context, question format, and the question's assessment objective.

Do not evaluate an answer in isolation. Do not assume that a longer answer is
better. Do not reward verbosity, confidence, accent, language prestige, or
similarity to a preferred sample answer. Evaluate only what the response
demonstrates.

## 4. Scoring dimensions

The CSV contains ten dimensions:

1. Relevance
2. Domain accuracy
3. Specificity
4. Contribution clarity
5. Reasoning quality
6. Evidence quality
7. Outcome and impact
8. Reflection and learning
9. Communication clarity
10. Ethical judgment

The first nine are standard dimensions. Ethical judgment is conditional.
Not every dimension necessarily applies to every question.

For each dimension, complete these three columns:

- `<dimension>_status`
- `<dimension>_score`
- `<dimension>_rationale`

Use exactly one of these status values:

| Status | Meaning |
|---|---|
| `scored` | The dimension applies to the question and must receive a score. |
| `not_applicable` | The dimension is not relevant to the question's assessment objective. |

When status is `scored`, enter an integer score from 1 to 5 and provide a
written rationale. When status is `not_applicable`, leave the score cell
empty and explain why the dimension does not apply in the rationale cell.

Every dimension requires a rationale of at least 10 characters.

### Applicability rule

Do not mark a dimension as not applicable merely because the answer does not
demonstrate it. For example, if a question asks about the outcome of an action
and the answer gives no outcome, outcome and impact remains applicable and
should receive an appropriately low score.

Ethical judgment should be scored when ethical conduct, fairness, privacy,
responsibility, procedural integrity, or a similar issue forms part of the
question's assessment objective. Otherwise, mark it `not_applicable` and
explain why.

## 5. Five-point ordinal scale

Use this scale for every applicable dimension:

| Score | Interpretation | General guidance |
|---:|---|---|
| 1 | Not demonstrated or materially incorrect | The answer fails to demonstrate the required element or contains a material error. |
| 2 | Limited | Some relevant information is present, but important gaps or weaknesses remain. |
| 3 | Adequate | The answer sufficiently addresses the requirement, although limitations remain. |
| 4 | Strong | The answer provides clear, relevant, well-supported evidence. |
| 5 | Exceptional | The answer demonstrates particularly strong, precise, and convincing evidence for the dimension. |

Scores are ordinal. Do not assume that the difference between 1 and 2 is
equivalent to the difference between 4 and 5. Do not award a high score simply
because an answer sounds polished.

## 6. Overall quality label

Complete:

- `overall_quality_label`
- `overall_quality_rationale`

Use exactly one of these lowercase values:

| Label | CSV value |
|---|---|
| Inadequate | `inadequate` |
| Weak | `weak` |
| Acceptable | `acceptable` |
| Strong | `strong` |
| Exceptional | `exceptional` |

The overall quality label is a separate holistic judgment. Do not calculate
it by averaging dimension scores. Consider the answer as a whole, its
relevance to the question, the quality of its evidence, and the requirements
of the role and question. Explain the main reasons for the chosen label.

## 7. Evidence annotation

Enter evidence as a valid JSON array in the single `evidence_items_json`
CSV cell. Each object must contain:

| Field | Required content |
|---|---|
| `evidence_type` | An evidence-type identifier listed below. |
| `status` | `present`, `partial`, or `missing`. |
| `rationale` | A short explanation of the evidence judgment. |
| `span_start` | Zero-based start offset, or `null` for missing evidence. |
| `span_end` | End offset, or `null` for missing evidence. |

Use only these evidence-type identifiers:

- `situation_context`
- `task_or_objective`
- `personal_contribution`
- `action_taken`
- `reasoning`
- `constraints_and_tradeoffs`
- `stakeholders`
- `outcome`
- `measurable_result`
- `reflection`
- `learning`

These are evidence types, not competency identifiers. For example,
`reflection` is an evidence type; `reflective_practice` is a competency.

### Evidence status and spans

| Status | Meaning | Span rule |
|---|---|---|
| `present` | The answer explicitly provides the evidence. | Both offsets required. |
| `partial` | The answer provides some evidence, but it is incomplete or ambiguous. | Both offsets required. |
| `missing` | The answer does not provide the expected evidence. | Both offsets must be `null`. |

Offsets refer to the original `answer_text` in the CSV. Use zero-based
Unicode code-point indexing. `span_start` is inclusive and `span_end` is
exclusive. The selected span must have positive length. Do not edit,
rephrase, normalize, or otherwise alter the original answer.

The selected text must match:

`answer_text[span_start:span_end]`

Evidence spans identify what the answer actually says. Do not turn an
evaluator's inference into an observed fact.

### Evidence JSON example

For an answer beginning:

`I checked the invoice and found the credit note had been entered twice.`

A valid illustrative annotation is:

```json
[
  {
    "evidence_type": "action_taken",
    "status": "present",
    "rationale": "The response explicitly describes checking the invoice.",
    "span_start": 0,
    "span_end": 21
  },
  {
    "evidence_type": "measurable_result",
    "status": "missing",
    "rationale": "No quantified result is reported.",
    "span_start": null,
    "span_end": null
  }
]
```

The first span selects `I checked the invoice`. The second item records that
a measurable result is missing. This is an illustrative example, not a
reference answer or expected rating for any pilot case.

Include multiple objects in the JSON array when multiple evidence items are
relevant. The JSON must be syntactically valid and contained in one CSV cell.

## 8. Confidence and uncertainty

Complete `confidence` and `uncertainty_notes`.

Confidence must be a numeric value between `0.0` and `1.0`, inclusive. It
describes your confidence in your evaluation, not the confidence expressed
by the person in the answer.

Use uncertainty notes to identify genuine difficulties, such as ambiguous
wording, insufficient job context, multiple reasonable interpretations,
unclear applicability, or difficulty identifying an evidence span. Leave
the notes empty when there is no material uncertainty.

## 9. Annotation duration and timestamp

Complete:

- `annotation_duration_seconds`
- `annotated_at`

Record the approximate time spent evaluating that individual case in
seconds. Record the completion timestamp in ISO 8601 format, including the
timezone offset, for example:

`2026-12-19T18:30:00+05:30`

Do not enter the pilot creation timestamp as the annotation timestamp.

## 10. CSV completion rules

For each of the 40 rows:

1. Retain the original identifiers and context.
2. Read the question and answer.
3. Complete all ten dimension status fields.
4. Enter a score or leave the score empty according to the status.
5. Provide a rationale for every dimension.
6. Enter the evidence JSON array.
7. Select one overall quality label and provide its rationale.
8. Enter confidence and any uncertainty notes.
9. Record annotation duration and completion timestamp.

Do not delete or duplicate rows, change IDs, edit question or answer text,
rename required columns, use arbitrary defaults, convert missing scores to
zero, or insert formulas in place of annotation values.

Save the completed packet as CSV, preserving the original column names.
Return it to the pilot coordinator using the agreed secure channel.

## 11. Independent review and disagreement

Do not compare ratings before both reviewers submit their independent
annotations. The project will preserve both original evaluations.

Planned analyses include exact score agreement, adjacent score agreement,
applicability agreement, linear and quadratic weighted Cohen's kappa, and
ordinal Krippendorff's alpha. Results will be reported with relevant sample
counts and missingness.

Where adjudication is required, it will be stored as a separate record.
Original reviewer evaluations must never be overwritten.

## 12. Fairness and ethical safeguards

Evaluate the response against the relevant question and job context. Do not
use accent or dialect as a proxy for competence, English fluency as a
universal measure of ability, institution prestige as a substitute for
evidence, or regional, social, or demographic assumptions.

Do not make personality judgments or unsupported psychological
interpretations. The pilot must not be used to rank real candidates,
diagnose personality, or claim hiring suitability.

## 13. Final reviewer checklist

Before returning your packet, confirm:

- [ ] All 40 cases are present.
- [ ] No original IDs or question/answer text were changed.
- [ ] All ten dimension statuses are completed for every case.
- [ ] Every scored dimension has an integer score from 1 to 5.
- [ ] Every not-applicable dimension has a blank score.
- [ ] Every dimension has a written rationale.
- [ ] Evidence JSON is syntactically valid.
- [ ] Evidence spans match the original answer text.
- [ ] Every case has an overall quality label and rationale.
- [ ] Confidence is between 0.0 and 1.0.
- [ ] Annotation duration and timestamp are recorded.
- [ ] The file is saved as CSV and returned securely.

Honest disagreement and documented uncertainty are more useful to this
research than artificially consistent scores.
