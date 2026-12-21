# INTERVIEW-X

**An evidence-centred research framework for interview data, answer evaluation, and adaptive conversation research.**

[![CI](https://github.com/Litap-AI/INTERVIEW-X/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Litap-AI/INTERVIEW-X/actions/workflows/ci.yml)

**Organisation:** Litap-AI
**Version:** 0.1.0
**Status:** Research and development
**Python:** 3.15+

## Overview

INTERVIEW-X is a research project for representing and analysing interview questions, candidate-answer examples, answer evidence, rubric-based evaluations, follow-up questions, and multi-turn interview conversations.

Its central relationship is:

**Question → Context → Competency → Answer → Evidence → Evaluation → Follow-up → Conversation**

The project aims to make interview-answer evaluation structured, explainable, evidence-centred, and reproducible.

This is a research and development framework, not a validated hiring assessment instrument or production automated-interview system.

## Research areas

| Area | Purpose |
|---|---|
| Question intelligence | Question formats, intent, role context, difficulty, and competencies. |
| Answer intelligence | Diverse answers, evidence, missing evidence, and rationales. |
| Evidence-based evaluation | Versioned rubric, provenance, uncertainty, and review status. |
| Conversation intelligence | Interviewer and candidate turns, follow-ups, and conversation transitions. |

## Current implementation

- Pydantic schemas for questions, answers, evaluations, evidence, and conversation turns.
- JSON Schema exports.
- Core interview taxonomy and India regional profile.
- Draft ordinal answer-evaluation rubric with ten dimensions.
- Provenance and review-status validation.
- Evidence spans using answer-text character offsets.
- Cross-record relationship validation.
- Dataset-bundle validation.
- Deterministic question-grouped dataset splitting.
- Reliability-analysis utilities for future human annotation.
- Synthetic example dataset and automated tests.

### Taxonomy

The current taxonomy contains:

- 9 question formats
- 9 question intents
- 15 job families
- 6 competency families
- 11 evidence types

The India regional profile includes NSQF levels 1–8.

### Evaluation rubric

Ten evaluation dimensions:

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

Ethical judgment is conditional on the question's assessment objective. Overall quality labels are holistic and are not calculated by averaging dimension scores.

## Expanded development experiment

The current local experiment contains:

| Record type | Count |
|---|---:|
| Questions | 40 |
| Answers | 160 |
| Evaluations | 160 |
| Question/scenario groups | 40 |

Each question has one original synthetic answer and three generated answer variants. The inadequate, weak, and exceptional design profiles describe generation intent, not ground-truth evaluation labels.

### Diagnostic split

Seed: `20261220`

| Partition | Groups | Questions | Answers | Evaluations |
|---|---:|---:|---:|---:|
| Train | 30 | 30 | 120 | 120 |
| Validation | 5 | 5 | 20 | 20 |
| Test | 5 | 5 | 20 | 20 |
| **Total** | **40** | **40** | **160** | **160** |

An independent audit checked source checksums, record preservation, identifier uniqueness, question-answer-evaluation links, partition overlap, and group leakage.

The expanded development data and split outputs are generated under `data/interim/`, which is excluded by the default `.gitignore`. They are local development artifacts and are not automatically included in a public repository checkout.

### Model-evaluation label distribution

| Label | Count |
|---|---:|
| Inadequate | 40 |
| Weak | 36 |
| Acceptable | 23 |
| Strong | 61 |
| Exceptional | 0 |
| **Total** | **160** |

These are single-model silver annotations. The answer-generation and evaluation processes are not independent sources of ground truth and may contain correlated errors. Confidence values are not calibrated.

## Research limitations

- Examples and generated answers are synthetic, not real candidate responses.
- Model evaluations remain unreviewed.
- Design profiles are not gold labels.
- The current split is for development diagnostics, not benchmark performance claims.
- The test partition contains only five question groups.
- No psychometric validity, criterion validity, generalisability, or hiring-suitability claim is established.
- Independent human annotation and adjudication have not yet been completed.
- No human inter-rater reliability result is claimed.

A defensible held-out benchmark requires independent human reference annotations or a justified external reference standard, documented review procedures, and a test set isolated from model development.

## Installation

Install Python 3.15 and `uv`.

Clone the repository:

`git clone https://github.com/Litap-AI/INTERVIEW-X.git`

`cd INTERVIEW-X`

Install the project environment:

`uv python install`

`uv sync --locked --all-groups`

## Command-line interface

Display available commands:

`uv run interview-x --help`

Display version:

`uv run interview-x --version`

Validate taxonomy:

`uv run interview-x validate-taxonomy --repository-root .`

Validate the example bundle:

`uv run interview-x validate-bundle data/examples/interview_x_demo_001 --repository-root .`

## Development and testing

Run tests:

`uv run pytest -q`

Run lint:

`uv run ruff check .`

Run taxonomy validation:

`uv run python scripts/validate_taxonomy.py`

Run example-bundle validation:

`uv run python scripts/validate_bundle.py`

The GitHub Actions workflow is intended to run validation, tests, lint, and package-build checks on pushes and pull requests to `main`.

## Repository structure

- `docs/` : research, architecture, annotation, and dataset documentation.
- `data/` : example and pilot data.
- `schemas/` : JSON Schema contracts.
- `scripts/` : generation, integration, validation, and split utilities.
- `src/interview_x/` : Python package and validation logic.
- `taxonomy/` : core and regional taxonomies.
- `tests/` : automated tests.
- `rust/` : Rust development components.

## Responsible use

INTERVIEW-X is intended for research into structured interview data and answer-evaluation methods.

It is not designed or validated to automatically decide who should be hired, rank candidates for employment suitability, or diagnose personality or mental-health conditions.

Accent, dialect, language fluency, institutional prestige, and demographic proxies must not be treated as general measures of competence. Evaluation should remain tied to the stated assessment objective and observable evidence.

## Roadmap

1. Complete independent human annotation of the pilot.
2. Analyse reviewer agreement and disagreements.
3. Revise and version the rubric.
4. Review semantic scenario groups and near-duplicate leakage.
5. Expand role, domain, language, and conversation coverage.
6. Establish baselines using independently reviewed reference data.
7. Complete fairness, data-rights, and release-readiness reviews.
8. Publish a separately versioned dataset and benchmark when supported by evidence.

## Documentation

- [Project Charter](docs/PROJECT_CHARTER.md)
- [Taxonomy Design](docs/architecture/TAXONOMY_DESIGN.md)
- [Answer Evaluation Rubric](docs/annotation/ANSWER_EVALUATION_RUBRIC.md)
- [Human Annotation Pilot Protocol](docs/annotation/PILOT_PROTOCOL.md)
- [Reviewer Guide](docs/annotation/REVIEWER_GUIDE.md)
- [Leakage-Safe Splits](docs/dataset/LEAKAGE_SAFE_SPLITS.md)
- [Answer Variant Generation Protocol](docs/dataset/ANSWER_VARIANT_GENERATION_PROTOCOL.md)
- [Pilot Freeze and Expansion Checklist](docs/dataset/PILOT_FREEZE_AND_EXPANSION_CHECKLIST.md)

## Licensing

Software and dataset licences have not yet been selected. Source rights, model-output terms, attribution requirements, and redistribution compatibility must be reviewed before licensing or redistributing project code and data.

Public repository visibility should not be interpreted as blanket permission to reuse its contents.

---

**INTERVIEW-X | Litap-AI | Research and development**
