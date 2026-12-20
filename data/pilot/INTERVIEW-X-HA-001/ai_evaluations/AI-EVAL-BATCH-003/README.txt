INTERVIEW-X | AI EVALUATION BATCH 003
=====================================

Pilot: INTERVIEW-X-HA-001
Batch: AI-EVAL-BATCH-003
Cases: HA001-017 through HA001-024
Category: Technical / domain knowledge explanation
Rubric: 0.1.0

Contents
--------
- ai_evaluations_batch_003.jsonl
- ai_evaluations_batch_003_summary.csv
- manifest.json

Label distribution
------------------
{"strong": 7, "acceptable": 1}

Important interpretation
------------------------
These are provisional AI-generated silver labels for dataset development.
They are not human annotations, independently reviewed labels, gold-standard
ground truth, or evidence of psychometric validity. All records use:
- evaluation_method: model
- evaluator_model_id: openai:gpt-6
- review_status: unreviewed

The original human-reviewer packets must remain blank and unchanged.
Do not combine these model labels with human annotations as though they
were produced by the same evaluator type.

Evidence offsets
----------------
Evidence spans use Unicode code-point offsets into the original answer text.
Start is inclusive; end is exclusive. The original answer text is not copied
into this batch and must remain unchanged in the pilot source files.

Local validation
----------------
Run the Pydantic schema, rubric, answer-reference, and evidence-offset checks
against your local INTERVIEW-X checkout before merging this batch into any
consolidated dataset.
