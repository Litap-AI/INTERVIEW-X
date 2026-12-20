# Answer Variant Integration

The five batches add 3 synthetic variants to each of the 40 pilot questions.
This integration creates a derived answer set with 4 answers per question:
1 original synthetic answer and 3 AI-generated variants.

The expanded file is deliberately separate from the frozen pilot and from the
original source files. Evaluation and split assignment are separate operations.
All variants inherit the split of their source question when the expanded
dataset's split files are built.

Generated design profiles remain sidecar metadata. They must not be treated as
ground truth or evaluation results.
