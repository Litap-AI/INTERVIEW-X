# INTERVIEW-X Answer Variant Generation Protocol

**Version:** 0.1.0\
**Status:** Proposed controlled synthetic expansion\
**Applies to:** INTERVIEW-X-HA-001 question set\
**Original pilot:** 40 questions, 40 answers, 40 single-model silver evaluations

## 1. Purpose

The initial pilot answers received only `strong` or `acceptable` model labels.
The expansion will add deliberately varied synthetic responses so that the
evaluation pipeline can be examined across a wider range of answer quality.

The expansion must not rewrite or replace any original pilot answer or its
evaluation. Every new answer receives a distinct answer ID and explicit
AI-generation provenance.

## 2. Proposed expansion size

Add three distinct answer variants for each of the 40 original questions:

| Design profile | New variants | Purpose |
|---|---:|---|
| Inadequate | 40 | Does not satisfy the core request or contains a material misconception |
| Weak | 40 | Partially relevant but has important omissions, unsupported claims, or shallow reasoning |
| Exceptional | 40 | Nuanced, context-sensitive, well-supported response with appropriate limits and trade-offs |
| **Total new answers** | **120** | Three additional answers per question |

The 40 original answers remain unchanged. The resulting target corpus will contain
40 questions, 160 answers, and (after evaluation) up to 160 evaluation records.

These profile names describe the *intended construction condition*. They are not
reference scores, gold labels, or evidence that an evaluator has correctly
classified the response. The evaluator's output must remain a separate record.

## 3. Distinguish intended profile from evaluated label

`AnswerRecord` is a strict schema and must not be extended with an unapproved
field. Store the intended construction profile in a sidecar CSV or JSONL file,
keyed by `answer_id`:

- `answer_id`
- `question_id`
- `variant_id`
- `design_profile`
- `generation_method`
- `model_id`
- `model_revision`
- `prompt_template_version`
- `review_status`
- `profile_rationale`
- `is_reference_label` (always `false`)

Do not copy `design_profile` into `AnswerEvaluationRecord.overall_quality_label`.
The evaluation label must be independently generated and stored as `evaluation_method="model"`,
`evaluator_model_id="openai:gpt-6"`, and `review_status="unreviewed"`.

## 4. Provenance for generated variants

Every generated variant should use a provenance record with:

```json
{
  "origin_type": "ai_generated",
  "generation_method": "model_generated",
  "model_id": "openai:gpt-6",
  "model_revision": "gpt-6",
  "prompt_template_version": "answer-variants-0.1.0",
  "pipeline_version": "0.1.0",
  "review_status": "unreviewed"
}
```

`created_at` must be a timezone-aware timestamp. The actual model and prompt
version used must be recorded accurately. If a future generator uses another
model, record that model rather than copying these example values.

## 5. Profile construction rules

### Inadequate

- Answer the same general topic but fail the central task.
- For factual or technical questions, a clear core misconception may be used.
- For scenario and case questions, omit essential steps or rely on an unsafe,
  procedurally invalid, or plainly unsupported assumption where relevant.
- For behavioural and reflective questions, provide no usable example or
  fail to address the requested reflection.
- Do not use offensive, discriminatory, or personally abusive content.

### Weak

- Include some relevant content.
- Keep the answer generic, incomplete, poorly prioritised, or weakly supported.
- Omit important constraints, evidence, verification, reflection, or outcomes
  that the question explicitly requests.
- Avoid making it so wrong that it is indistinguishable from an inadequate answer.

### Exceptional

- Directly address every material part of the question.
- Demonstrate accurate, context-sensitive reasoning.
- Include concrete evidence, steps, examples, and relevant constraints.
- Discuss trade-offs, uncertainty, verification, and limits where appropriate.
- For case questions, propose credible measures and guardrails.
- For behavioural questions, distinguish personal contribution from team action
  and explain credible outcomes and learning.
- Do not reward verbosity, jargon, confidence, accent, or preferred wording.

## 6. Format-specific guidance

| Question format | Inadequate / weak distinction | Exceptional evidence |
|---|---|---|
| Behavioural past | No specific event / vague event with unclear personal role | Context, task, attributable actions, outcome, reflection |
| Situational hypothetical | Misses main risk / gives generic unprioritised action | Risk assessment, stakeholders, decision criteria, escalation, trade-offs |
| Knowledge explanation | Material misconception / partial definition | Accurate definition, example, limitation, edge case |
| Case problem-solving | Jumps to solution / incomplete diagnosis | Segmentation, evidence, competing hypotheses, pilot, metrics, guardrails |
| Motivation / reflection | Generic preference / limited example or self-awareness | Specific motivation, observable learning, reflection, credible next steps |

## 7. Leakage-safe split policy

All answer variants for a question must inherit the split assigned to that question.
The original question/scenario group is the split unit.

If two different question IDs are semantically related or generated from a shared
scenario template, map them to one shared `group_id` in `group_overrides.csv`
before regenerating splits.

Do not place variants of one question across train, validation, and test.

## 8. Evaluation and quality control

- Preserve the source question and original answer exactly.
- Validate every generated answer with the current Pydantic schema.
- Validate all answer-to-question foreign keys.
- Evaluate each new response with the existing rubric, selecting applicability
  by question type.
- Evidence spans must be exact substrings of the answer and use Unicode
  code-point offsets, start inclusive and end exclusive.
- Keep model evaluations separate from intended profile metadata.
- Use a human review sample when reviewers become available; do not claim human
  validation from model self-evaluation.
- Report intended-profile distribution and evaluator-label distribution separately.
- Report disagreements between intended profile and model evaluation as
  diagnostic observations, not as ground-truth errors.

## 9. Release limitations

The expanded data remains synthetic and AI-generated. Single-model evaluations
are silver labels. Neither intended profiles nor model scores establish
psychometric validity or suitability for hiring decisions.

The current pilot and its freeze snapshot must remain immutable. Expanded data
should be released under a new dataset version after provenance, schema,
evidence, group, and split checks pass.
