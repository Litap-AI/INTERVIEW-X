INTERVIEW-X | AI EVALUATION BATCH 005
=====================================

Pilot: INTERVIEW-X-HA-001
Batch: AI-EVAL-BATCH-005
Cases: HA001-033 through HA001-040
Category: Motivation / Reflection
Rubric: 0.1.0

Contents
--------
- ai_evaluations_batch_005.jsonl
- ai_evaluations_batch_005_summary.csv
- manifest.json

Label distribution
------------------
{"acceptable": 3, "strong": 5}

Important interpretation
------------------------
These are provisional AI-generated silver labels for dataset development.
They are not human annotations, independently reviewed labels, gold-standard
ground truth, or evidence of psychometric validity. All records use:
- evaluation_method: model
- evaluator_model_id: openai:gpt-6
- review_status: unreviewed

Contribution clarity is scored for HA001-035 and HA001-040 because those
questions explicitly elicit a past experience and what the respondent did.
Ethical judgment is scored only for HA001-038, whose question explicitly
asks about honesty in customer relationships. Non-elicited dimensions are
marked not_applicable rather than assigned artificial scores.

The original human-reviewer packets must remain blank and unchanged.
Do not combine these model labels with human annotations as though they
were produced by the same evaluator type.

Evidence offsets
----------------
Evidence spans use Unicode code-point offsets into the original answer text.
Start is inclusive; end is exclusive. Original answer text remains unchanged.

Local validation
----------------
Run the Pydantic schema, rubric, answer-reference, and evidence-offset checks
against your local INTERVIEW-X checkout before merging this batch into any
consolidated dataset.
