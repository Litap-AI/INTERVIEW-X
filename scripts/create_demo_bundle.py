"""Create a synthetic end-to-end INTERVIEW-X demonstration bundle."""

import json
from datetime import datetime, timedelta, timezone
from itertools import pairwise
from pathlib import Path
from typing import Literal
from uuid import UUID

from interview_x.schemas.records import (
    AnswerEvaluationRecord,
    AnswerRecord,
    ConversationTurnRecord,
    DimensionScore,
    EvidenceItem,
    ProvenanceRecord,
    QuestionRecord,
    validate_evaluation_against_answer,
)
from interview_x.taxonomy.loader import load_taxonomy_files
from interview_x.taxonomy.record_validator import validate_question_taxonomy
from interview_x.taxonomy.rubric_loader import load_answer_rubric

ROOT = Path(__file__).resolve().parents[1]

EvidenceStatus = Literal["present", "partial", "missing"]
OverallQualityLabel = Literal[
    "inadequate",
    "weak",
    "acceptable",
    "strong",
    "exceptional",
]
OUTPUT = ROOT / "data" / "examples" / "interview_x_demo_001"

CREATED_AT = datetime(
    2026,
    12,
    19,
    12,
    0,
    tzinfo=timezone(timedelta(hours=5, minutes=30)),
)

DEMO_NOTE = (
    "Synthetic demonstration annotation only. "
    "Scores and labels are illustrative, not empirical or expert-validated."
)


def uid(value: int) -> UUID:
    return UUID(f"10000000-0000-4000-8000-{value:012d}")


def provenance() -> ProvenanceRecord:
    return ProvenanceRecord(
        origin_type="synthetic_scenario",
        generation_method="rule_based",
        pipeline_version="0.1.0",
        created_at=CREATED_AT,
        review_status="unreviewed",
    )


def make_question(
    question_id: UUID,
    text: str,
    question_format: str,
    intents: list[str],
    evidence_types: list[str],
) -> QuestionRecord:
    return QuestionRecord(
        question_id=question_id,
        question_text=text,
        language="en",
        question_format=question_format,
        question_intents=intents,
        job_family="software_engineering",
        job_role="Software Engineer",
        seniority_level="mid_level",
        difficulty_level="applied",
        competency_ids=[
            "conflict_management",
            "communication",
            "decision_making",
        ],
        expected_evidence_types=evidence_types,
        industry_sector="information_technology",
        country_code="IN",
        region_profile_id="india",
        employment_context="private_sector_interview",
        provenance=provenance(),
    )


def make_answer(
    answer_id: UUID,
    question_id: UUID,
    text: str,
) -> AnswerRecord:
    return AnswerRecord(
        answer_id=answer_id,
        question_id=question_id,
        response_text=text,
        language="en",
        provenance=provenance(),
    )


def evidence(
    text: str,
    evidence_type: str,
    phrase: str | None,
    status: EvidenceStatus,
    rationale: str,
) -> EvidenceItem:
    if status == "missing":
        return EvidenceItem(
            evidence_type=evidence_type,
            status="missing",
            rationale=rationale,
        )

    if not phrase:
        raise ValueError("Present or partial evidence requires a phrase")

    start = text.find(phrase)
    if start < 0:
        raise ValueError(f"Evidence phrase not found in answer: {phrase}")

    return EvidenceItem(
        evidence_type=evidence_type,
        status=status,
        rationale=rationale,
        span_start=start,
        span_end=start + len(phrase),
    )


def dimension(
    name: str,
    score: int,
    rationale: str,
) -> DimensionScore:
    return DimensionScore(
        dimension_id=name,
        score=score,
        rationale=rationale,
    )


def make_evaluation(
    evaluation_id: UUID,
    answer: AnswerRecord,
    quality: OverallQualityLabel,
    scores: list[DimensionScore],
    evidence_items: list[EvidenceItem],
) -> AnswerEvaluationRecord:
    rubric = load_answer_rubric(ROOT)
    supplied_scores = {item.dimension_id: item for item in scores}

    for rubric_dimension in rubric.dimensions:
        supplied_scores.setdefault(
            rubric_dimension.id,
            DimensionScore(
                dimension_id=rubric_dimension.id,
                status="not_applicable",
                score=None,
                rationale=(
                    "This dimension was not elicited by the question's "
                    "defined assessment objective."
                ),
            ),
        )

    return AnswerEvaluationRecord(
        evaluation_id=evaluation_id,
        answer_id=answer.answer_id,
        question_id=answer.question_id,
        rubric_version="0.1.0",
        dimension_scores=list(supplied_scores.values()),
        evidence_items=evidence_items,
        overall_quality_label=quality,
        overall_quality_rationale=(
            f"Synthetic illustrative rationale for the {quality} label. "
            "This is not an expert-validated judgment."
        ),
        evaluation_method="illustrative",
        confidence=0.70,
        methodology_note=DEMO_NOTE,
        review_status="unreviewed",
    )


def write_jsonl(path: Path, records: list) -> None:
    lines = [
        json.dumps(
            record.model_dump(mode="json"),
            ensure_ascii=False,
        )
        for record in records
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    taxonomy, _india = load_taxonomy_files(ROOT)

    primary_qid = uid(1)
    followup_qid = uid(2)

    primary_question = make_question(
        primary_qid,
        (
            "Tell me about a time when two colleagues disagreed about "
            "how to deliver a project under a tight deadline. "
            "How did you handle the disagreement, and what happened?"
        ),
        "behavioral_past",
        ["elicit_past_evidence"],
        [
            "situation_context",
            "personal_contribution",
            "action_taken",
            "reasoning",
            "outcome",
            "reflection",
        ],
    )

    followup_question = make_question(
        followup_qid,
        (
            "Which criteria did you use to choose between the two "
            "approaches, and how did you help both colleagues commit "
            "to the decision?"
        ),
        "clarification_probe",
        ["clarify_or_verify_claim", "elicit_past_evidence"],
        [
            "reasoning",
            "constraints_and_tradeoffs",
            "personal_contribution",
            "action_taken",
        ],
    )

    questions = [primary_question, followup_question]

    for question in questions:
        validate_question_taxonomy(question, taxonomy)

    weak_text = (
        "I would listen to both colleagues and ask them to work together. "
        "Communication is important, so I would make sure everyone "
        "understood the deadline and tried to finish the project."
    )

    acceptable_text = (
        "On a university software project, two developers disagreed about "
        "whether to rebuild a reporting module or keep the existing version. "
        "I asked each person to explain the risks, compared the options "
        "against our deadline, and proposed keeping the module while "
        "fixing the highest-impact issues. We submitted the project on time."
    )

    strong_text = (
        "During a release at my previous company, two developers disagreed "
        "about rewriting a reporting service or patching the existing "
        "implementation. I facilitated a short review: each person listed "
        "the customer impact, delivery risk, and estimated effort. I compared "
        "those points with the release deadline and proposed keeping the "
        "current service while fixing two high-severity defects and deferring "
        "a low-priority refactor. I documented the decision and assigned "
        "owners to each task. We shipped on schedule, resolved the reported "
        "defects, and avoided introducing an untested rewrite. Afterwards, "
        "I asked the team to record the decision criteria for future planning."
    )

    followup_text = (
        "I compared customer impact, delivery risk, and estimated effort. "
        "The rewrite offered a cleaner design but could not be tested fully "
        "before the deadline. I summarised that trade-off, asked each "
        "developer to challenge the assumptions, and recorded the decision "
        "and task owners. Both agreed to patch the existing service and "
        "defer the rewrite."
    )

    weak = make_answer(uid(101), primary_qid, weak_text)
    acceptable = make_answer(uid(102), primary_qid, acceptable_text)
    strong = make_answer(uid(103), primary_qid, strong_text)
    followup_answer = make_answer(uid(104), followup_qid, followup_text)

    answers = [weak, acceptable, strong, followup_answer]

    weak_evaluation = make_evaluation(
        uid(201),
        weak,
        "weak",
        [
            dimension(
                "relevance",
                2,
                "The response addresses the topic but not the past-event request.",
            ),
            dimension(
                "specificity", 1, "No concrete event or workplace context is described."
            ),
            dimension(
                "contribution_clarity",
                2,
                "A proposed action is mentioned, not an actual contribution.",
            ),
            dimension(
                "reasoning_quality",
                1,
                "No decision criteria or reasoning are provided.",
            ),
            dimension(
                "outcome_and_impact", 1, "No result from a real event is reported."
            ),
        ],
        [
            evidence(
                weak_text,
                "action_taken",
                "listen to both colleagues",
                "partial",
                "A generic intended action appears, but no past action is evidenced.",
            ),
            evidence(
                weak_text,
                "situation_context",
                None,
                "missing",
                "The response gives no specific past situation.",
            ),
            evidence(
                weak_text, "outcome", None, "missing", "No actual outcome is described."
            ),
        ],
    )

    acceptable_evaluation = make_evaluation(
        uid(202),
        acceptable,
        "acceptable",
        [
            dimension(
                "relevance", 4, "The response addresses the disagreement and deadline."
            ),
            dimension(
                "specificity", 3, "A project context and disagreement are identified."
            ),
            dimension(
                "contribution_clarity",
                3,
                "The candidate describes asking questions and proposing an option.",
            ),
            dimension(
                "reasoning_quality", 3, "The deadline and risks inform the decision."
            ),
            dimension(
                "outcome_and_impact",
                3,
                "A delivery outcome is stated but not quantified.",
            ),
        ],
        [
            evidence(
                acceptable_text,
                "situation_context",
                "two developers disagreed about whether to rebuild a reporting module or keep the existing version",
                "present",
                "The project disagreement and alternatives are identifiable.",
            ),
            evidence(
                acceptable_text,
                "personal_contribution",
                "I asked each person to explain the risks",
                "present",
                "A specific interviewer-relevant personal action is described.",
            ),
            evidence(
                acceptable_text,
                "reasoning",
                "compared the options against our deadline",
                "present",
                "The answer identifies a decision criterion.",
            ),
            evidence(
                acceptable_text,
                "outcome",
                "We submitted the project on time",
                "present",
                "The delivery outcome is stated.",
            ),
            evidence(
                acceptable_text,
                "measurable_result",
                None,
                "missing",
                "No quantitative impact or comparison is provided.",
            ),
        ],
    )

    strong_evaluation = make_evaluation(
        uid(203),
        strong,
        "strong",
        [
            dimension(
                "relevance",
                5,
                "The response directly addresses the behavioural question.",
            ),
            dimension(
                "specificity",
                4,
                "It includes a concrete release context and competing options.",
            ),
            dimension(
                "contribution_clarity",
                4,
                "The candidate's facilitation and ownership are explicit.",
            ),
            dimension(
                "reasoning_quality",
                4,
                "Customer impact, risk, effort, and deadline inform the choice.",
            ),
            dimension(
                "outcome_and_impact",
                4,
                "The delivery and defect outcomes are described.",
            ),
            dimension(
                "reflection_and_learning",
                4,
                "The answer includes a concrete learning-oriented follow-through.",
            ),
        ],
        [
            evidence(
                strong_text,
                "situation_context",
                "two developers disagreed about rewriting a reporting service or patching the existing implementation",
                "present",
                "The disagreement and alternatives are specific.",
            ),
            evidence(
                strong_text,
                "personal_contribution",
                "I facilitated a short review",
                "present",
                "The candidate explicitly identifies their role.",
            ),
            evidence(
                strong_text,
                "reasoning",
                "each person listed the customer impact, delivery risk, and estimated effort",
                "present",
                "The decision considered multiple relevant criteria.",
            ),
            evidence(
                strong_text,
                "action_taken",
                "I documented the decision and assigned owners to each task",
                "present",
                "The response describes follow-through and accountability.",
            ),
            evidence(
                strong_text,
                "outcome",
                "We shipped on schedule, resolved the reported defects, and avoided introducing an untested rewrite.",
                "present",
                "The response describes delivery and risk-related outcomes.",
            ),
            evidence(
                strong_text,
                "reflection",
                "I asked the team to record the decision criteria for future planning",
                "present",
                "The candidate identifies a learning-oriented team practice.",
            ),
        ],
    )

    followup_evaluation = make_evaluation(
        uid(204),
        followup_answer,
        "strong",
        [
            dimension(
                "relevance",
                5,
                "The response answers the follow-up about criteria and agreement.",
            ),
            dimension(
                "specificity",
                4,
                "It identifies explicit decision criteria and constraints.",
            ),
            dimension(
                "contribution_clarity",
                5,
                "The candidate describes their own facilitation and documentation.",
            ),
            dimension(
                "reasoning_quality",
                4,
                "The response explains why a rewrite was deferred.",
            ),
            dimension(
                "outcome_and_impact",
                3,
                "Agreement and the decision are reported without later impact measures.",
            ),
        ],
        [
            evidence(
                followup_text,
                "reasoning",
                "customer impact, delivery risk, and estimated effort",
                "present",
                "Three decision criteria are named.",
            ),
            evidence(
                followup_text,
                "constraints_and_tradeoffs",
                "could not be tested fully before the deadline",
                "present",
                "A delivery constraint is explicitly described.",
            ),
            evidence(
                followup_text,
                "personal_contribution",
                "I summarised that trade-off",
                "present",
                "The candidate describes a personal contribution.",
            ),
            evidence(
                followup_text,
                "action_taken",
                "recorded the decision and task owners",
                "present",
                "The candidate describes documenting implementation ownership.",
            ),
        ],
    )

    evaluations = [
        weak_evaluation,
        acceptable_evaluation,
        strong_evaluation,
        followup_evaluation,
    ]

    answer_by_id = {answer.answer_id: answer for answer in answers}
    question_by_id = {question.question_id: question for question in questions}

    for evaluation in evaluations:
        validate_evaluation_against_answer(
            evaluation,
            answer_by_id[evaluation.answer_id],
        )

    conversation_id = uid(501)

    turns = [
        ConversationTurnRecord(
            turn_id=uid(301),
            conversation_id=conversation_id,
            turn_index=0,
            turn_type="primary_question",
            speaker="interviewer",
            text=primary_question.question_text,
            question_id=primary_qid,
        ),
        ConversationTurnRecord(
            turn_id=uid(302),
            conversation_id=conversation_id,
            turn_index=1,
            parent_turn_id=uid(301),
            turn_type="candidate_response",
            speaker="candidate",
            text=strong_text,
            question_id=primary_qid,
            answer_id=strong.answer_id,
            evaluation_id=strong_evaluation.evaluation_id,
        ),
        ConversationTurnRecord(
            turn_id=uid(303),
            conversation_id=conversation_id,
            turn_index=2,
            parent_turn_id=uid(302),
            turn_type="follow_up_question",
            speaker="interviewer",
            text=followup_question.question_text,
            question_id=followup_qid,
            transition_type="evidence_probe",
            transition_rationale=(
                "Probe the decision criteria and personal contribution "
                "behind the candidate's account."
            ),
        ),
        ConversationTurnRecord(
            turn_id=uid(304),
            conversation_id=conversation_id,
            turn_index=3,
            parent_turn_id=uid(303),
            turn_type="clarification_response",
            speaker="candidate",
            text=followup_text,
            question_id=followup_qid,
            answer_id=followup_answer.answer_id,
            evaluation_id=followup_evaluation.evaluation_id,
        ),
    ]

    for turn in turns:
        if turn.question_id and turn.question_id not in question_by_id:
            raise ValueError(f"Unknown question in conversation: {turn.question_id}")

        if turn.answer_id:
            linked_answer = answer_by_id.get(turn.answer_id)
            if linked_answer is None:
                raise ValueError(f"Unknown answer in conversation: {turn.answer_id}")
            if linked_answer.question_id != turn.question_id:
                raise ValueError(
                    "Conversation turn links mismatched question and answer."
                )

    turn_ids = {turn.turn_id for turn in turns}
    for turn in turns:
        if turn.parent_turn_id and turn.parent_turn_id not in turn_ids:
            raise ValueError("Conversation contains an unknown parent turn.")

    for previous, current in pairwise(turns):
        if current.turn_index != previous.turn_index + 1:
            raise ValueError("Conversation turn indices must be sequential.")
        if current.parent_turn_id != previous.turn_id:
            raise ValueError("Demo conversation must form a linked turn sequence.")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    write_jsonl(OUTPUT / "questions.jsonl", questions)
    write_jsonl(OUTPUT / "answers.jsonl", answers)
    write_jsonl(OUTPUT / "evaluations.jsonl", evaluations)
    write_jsonl(OUTPUT / "conversation_turns.jsonl", turns)

    manifest = {
        "dataset_id": "interview_x_demo_001",
        "dataset_version": "0.1.0",
        "schema_version": "0.1.0",
        "created_at": CREATED_AT.isoformat(),
        "synthetic_only": True,
        "evaluation_status": "illustrative_not_validated",
        "license_status": "not_selected",
        "record_counts": {
            "questions": len(questions),
            "answers": len(answers),
            "evaluations": len(evaluations),
            "conversation_turns": len(turns),
        },
    }

    (OUTPUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    print("INTERVIEW-X demo bundle created and validated.")
    print(f"Output: {OUTPUT.relative_to(ROOT)}")
    for name, count in manifest["record_counts"].items():
        print(f"{name}: {count}")
    print("All provenance, taxonomy, evidence links and conversation links passed.")


if __name__ == "__main__":
    main()
