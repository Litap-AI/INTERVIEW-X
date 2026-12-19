# INTERVIEW-X Project Charter

**Project:** INTERVIEW-X  
**Organisation:** Litap-AI  
**Repository:** https://github.com/Litap-AI/INTERVIEW-X  
**Status:** Research and development  
**Primary purpose:** An open, psychology-informed, adaptive interview intelligence dataset for AI research, training, and benchmarking.

## 1. Vision

INTERVIEW-X aims to provide a research-grade dataset and reproducible benchmark suite for systems that understand interview questions, evaluate answer quality, identify evidence, and adapt interview conversations over multiple turns.

The project is not intended to be merely a large collection of interview questions and ideal answers. Its central contribution is structured, context-aware interview intelligence.

## 2. Research objectives

1. Build a broad, well-defined taxonomy of interview domains, roles, competencies, question types, and difficulty.
2. Represent multiple valid answer-quality levels rather than a single supposedly ideal response.
3. Annotate answers with transparent evaluation rubrics, supporting evidence, missing evidence, and uncertainty.
4. Model adaptive follow-up questions and multi-turn interview conversation paths.
5. Map relevant psychological theories and constructs to observable interview evidence, with explicit limitations.
6. Publish reproducible train, validation, test, and challenge benchmarks.
7. Provide provenance, quality controls, dataset documentation, and evaluation scripts.

## 3. Differentiating contribution

INTERVIEW-X will focus on four connected capabilities:

- **Question intelligence:** structured questions, roles, competencies, contexts, and difficulty.
- **Answer intelligence:** diverse responses, quality levels, evidence, rubrics, and rationale.
- **Psychology-informed interpretation:** theory-to-construct-to-indicator mappings, clearly distinguished from validated psychometric measurement.
- **Adaptive conversation intelligence:** context-aware follow-up selection, conversation transitions, and multi-turn evaluation.

## 4. Scope

The initial release will be English-first and designed to support multilingual expansion. It will cover HR, behavioural, situational, technical, professional, managerial, and related interview contexts.

The project will publish data and tooling for research, model training, and benchmarking. It will not make automated hiring suitability decisions or diagnose personality or mental-health conditions.

## 5. Data and research integrity

- Do not represent AI-generated examples as real human interview responses.
- Record source, generation method, model and prompt versions, timestamps, and review status.
- Audit source rights and licence compatibility before reuse or redistribution.
- Do not include personal candidate data or unlicensed private transcripts.
- Separate human-reviewed, expert-annotated, synthetic, and externally sourced records.
- Do not make claims of psychometric validity without appropriate validation studies.
- Split data by question family, source family, and conversation lineage to reduce leakage.
- Keep benchmark test data isolated from generation and tuning workflows.

## 6. Technical direction

The planned stack is:

- Python for orchestration, data processing, validation, and evaluation.
- Rust for selected performance-critical components.
- uv for Python environment and dependency management.
- Pydantic and JSON Schema for record validation and published contracts.
- Parquet and Apache Arrow for dataset storage and interchange.
- Polars and DuckDB for data engineering and analysis.
- pytest for automated tests.

Exact dependency versions and model choices will be verified for compatibility, benchmarked, and pinned. Python 3.15 is the intended primary Python version, subject to ecosystem compatibility checks.

## 7. Distribution constraint

The published dataset target is approximately 400 MB, with a hard maximum of 500 MB for the defined distribution package. The project will prioritise diversity, annotation quality, provenance, and usefulness over raw row count. Code, documentation, and large intermediate artifacts may be distributed separately where appropriate.

## 8. Development principles

Development will proceed in gated phases:

1. Project foundation
2. Research foundation and literature review
3. Domain and competency taxonomy
4. Data schema and annotation specification
5. Model and generation infrastructure
6. Data generation and expert review
7. Dataset engineering and leakage-safe splits
8. Benchmark engineering
9. Quality, fairness, and ethics audit
10. Documentation and publication
11. Independent evaluation

Each phase must be implemented, tested, documented, and reviewed before it is considered complete. Do not mark work complete without evidence.

## 9. Evaluation and release policy

The project will track functional completion, technical correctness, research quality, testing, and documentation. Critical validation failures block release. Benchmark results must report methodology, baselines, data splits, limitations, and uncertainty.

The dataset, code, schema, pipeline, and benchmark versions will be versioned independently where appropriate.

## 10. Licensing

Dataset and software licences are **not yet selected**. Licensing decisions will be made after reviewing source rights, intended reuse, attribution requirements, and compatibility between the data and code licences.

---

**Initial project commitment:** Build a compact, diverse, transparent, reproducible interview intelligence resource whose research value comes from adaptive conversations and evidence-based answer evaluation, not inflated record counts.
