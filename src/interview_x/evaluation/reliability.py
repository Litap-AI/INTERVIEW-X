"""Inter-rater agreement metrics for INTERVIEW-X ordinal evaluations."""

from collections.abc import Hashable, Mapping, Sequence
from itertools import combinations
from math import isclose

from interview_x.schemas.records import AnswerEvaluationRecord

DEFAULT_CATEGORIES = (1, 2, 3, 4, 5)


def _validate_categories(categories: Sequence[int]) -> tuple[int, ...]:
    result = tuple(categories)

    if len(result) < 2:
        raise ValueError("At least two ordered categories are required")

    if len(result) != len(set(result)):
        raise ValueError("Categories must be unique")

    if tuple(sorted(result)) != result:
        raise ValueError("Categories must be supplied in ordinal order")

    if any(isinstance(value, bool) or not isinstance(value, int) for value in result):
        raise ValueError("Categories must be integers")

    return result


def _validate_score(score: int, categories: tuple[int, ...]) -> None:
    if isinstance(score, bool) or not isinstance(score, int):
        raise TypeError("Ratings must be integer category values")

    if score not in categories:
        raise ValueError(f"Rating {score} is outside the defined categories")


def weighted_cohen_kappa(
    rater_a: Mapping[Hashable, int],
    rater_b: Mapping[Hashable, int],
    *,
    categories: Sequence[int] = DEFAULT_CATEGORIES,
    weighting: str = "quadratic",
) -> dict:
    """Calculate weighted Cohen's kappa on matched ordinal ratings.

    Missing units are excluded pairwise. The weighting scheme applies
    agreement weights:

      linear:    1 - |i-j| / (k-1)
      quadratic: 1 - ((i-j) / (k-1)) ** 2
    """
    ordered = _validate_categories(categories)

    if weighting not in {"linear", "quadratic"}:
        raise ValueError("weighting must be 'linear' or 'quadratic'")

    common_units = set(rater_a) & set(rater_b)
    pairs = []

    for unit in common_units:
        a = rater_a[unit]
        b = rater_b[unit]
        _validate_score(a, ordered)
        _validate_score(b, ordered)
        pairs.append((a, b))

    n = len(pairs)

    if n == 0:
        return {
            "value": None,
            "reason": "No matched ratings",
            "n_units": 0,
            "weighting": weighting,
            "exact_agreement": None,
            "adjacent_agreement": None,
        }

    index = {category: position for position, category in enumerate(ordered)}
    size = len(ordered)

    observed = [[0 for _ in range(size)] for _ in range(size)]

    row_counts = [0 for _ in range(size)]
    column_counts = [0 for _ in range(size)]

    for a, b in pairs:
        i = index[a]
        j = index[b]
        observed[i][j] += 1
        row_counts[i] += 1
        column_counts[j] += 1

    def agreement_weight(i: int, j: int) -> float:
        distance = abs(i - j) / (size - 1)

        if weighting == "linear":
            return 1.0 - distance

        return 1.0 - distance**2

    observed_weighted = (
        sum(
            observed[i][j] * agreement_weight(i, j)
            for i in range(size)
            for j in range(size)
        )
        / n
    )

    expected_weighted = sum(
        (row_counts[i] * column_counts[j] / (n * n)) * agreement_weight(i, j)
        for i in range(size)
        for j in range(size)
    )

    denominator = 1.0 - expected_weighted

    exact = sum(a == b for a, b in pairs) / n
    adjacent = sum(abs(a - b) <= 1 for a, b in pairs) / n

    if isclose(denominator, 0.0, abs_tol=1e-12):
        coefficient = None
        reason = "Expected disagreement is zero; kappa is undefined"
    else:
        coefficient = (observed_weighted - expected_weighted) / denominator
        reason = None

    return {
        "value": coefficient,
        "reason": reason,
        "n_units": n,
        "weighting": weighting,
        "observed_weighted_agreement": observed_weighted,
        "expected_weighted_agreement": expected_weighted,
        "exact_agreement": exact,
        "adjacent_agreement": adjacent,
    }


def krippendorff_alpha_ordinal(
    units: Mapping[Hashable, Sequence[int]],
    *,
    categories: Sequence[int] = DEFAULT_CATEGORIES,
) -> dict:
    """Calculate Krippendorff's alpha using an ordinal distance function.

    Each mapping entry represents one item and its ratings from available
    independent reviewers. Items with fewer than two ratings do not
    contribute pairable coincidences.

    Ordinal disagreement is frequency-dependent. For categories c < k:

      delta_squared(c, k) =
        (sum(n_g for g in [c, ..., k]) - (n_c + n_k) / 2) ** 2

    where n_g is the coincidence marginal for category g.
    """
    ordered = _validate_categories(categories)
    category_index = {category: i for i, category in enumerate(ordered)}
    size = len(ordered)

    coincidence = [[0.0 for _ in range(size)] for _ in range(size)]

    usable_units = 0
    paired_rating_count = 0

    for ratings in units.values():
        values = list(ratings)

        for score in values:
            _validate_score(score, ordered)

        if len(values) < 2:
            continue

        usable_units += 1
        paired_rating_count += len(values)
        divisor = len(values) - 1

        # Count ordered pairs of distinct reviewers' ratings.
        for first_index, first in enumerate(values):
            for second_index, second in enumerate(values):
                if first_index == second_index:
                    continue

                i = category_index[first]
                j = category_index[second]
                coincidence[i][j] += 1.0 / divisor

    if usable_units == 0 or paired_rating_count < 2:
        return {
            "value": None,
            "reason": "Fewer than two items have multiple ratings",
            "n_units": 0,
            "n_ratings": 0,
        }

    marginals = [sum(coincidence[i][j] for j in range(size)) for i in range(size)]

    total = sum(marginals)

    if total <= 1:
        return {
            "value": None,
            "reason": "Insufficient paired ratings",
            "n_units": usable_units,
            "n_ratings": paired_rating_count,
        }

    # Construct the ordinal difference matrix from pooled marginals.
    delta_squared = [[0.0 for _ in range(size)] for _ in range(size)]

    for i in range(size):
        for j in range(size):
            if i == j:
                continue

            low, high = sorted((i, j))
            cumulative = sum(marginals[low : high + 1])
            endpoint_average = (marginals[i] + marginals[j]) / 2.0
            delta_squared[i][j] = (cumulative - endpoint_average) ** 2

    observed_disagreement = (
        sum(
            coincidence[i][j] * delta_squared[i][j]
            for i in range(size)
            for j in range(size)
        )
        / total
    )

    # Expected coincidences under chance agreement.
    expected_disagreement_total = 0.0

    for i in range(size):
        for j in range(size):
            if i == j:
                expected = marginals[i] * (marginals[i] - 1.0) / (total - 1.0)
            else:
                expected = marginals[i] * marginals[j] / (total - 1.0)

            expected_disagreement_total += expected * delta_squared[i][j]

    expected_disagreement = expected_disagreement_total / total

    if isclose(expected_disagreement, 0.0, abs_tol=1e-12):
        return {
            "value": None,
            "reason": "Expected ordinal disagreement is zero; alpha is undefined",
            "n_units": usable_units,
            "n_ratings": paired_rating_count,
            "observed_disagreement": observed_disagreement,
            "expected_disagreement": expected_disagreement,
        }

    alpha = 1.0 - observed_disagreement / expected_disagreement

    return {
        "value": alpha,
        "reason": None,
        "n_units": usable_units,
        "n_ratings": paired_rating_count,
        "observed_disagreement": observed_disagreement,
        "expected_disagreement": expected_disagreement,
    }


def summarize_human_dimension_agreement(
    evaluations: Sequence[AnswerEvaluationRecord],
    dimension_id: str,
) -> dict:
    """Summarize independent human agreement for one rubric dimension.

    Adjudicated, consensus, model and illustrative evaluations are excluded.

    Applicability agreement is analysed separately from ordinal score
    agreement. Scores are compared only where both reviewers marked the
    dimension as scored.
    """
    by_answer: dict[Hashable, dict[str, object]] = {}

    for evaluation in evaluations:
        if evaluation.evaluation_method != "human":
            continue

        reviewer = evaluation.evaluator_id
        if not reviewer:
            raise ValueError("Human evaluation is missing evaluator_id")

        dimension_matches = [
            item
            for item in evaluation.dimension_scores
            if item.dimension_id == dimension_id
        ]

        if len(dimension_matches) != 1:
            raise ValueError(
                f"Expected exactly one '{dimension_id}' dimension "
                f"for evaluation {evaluation.evaluation_id}"
            )

        rating = dimension_matches[0]
        item_ratings = by_answer.setdefault(evaluation.answer_id, {})

        if reviewer in item_ratings:
            raise ValueError(
                f"Reviewer '{reviewer}' has multiple independent ratings "
                f"for answer {evaluation.answer_id}"
            )

        item_ratings[reviewer] = {
            "status": rating.status,
            "score": rating.score,
        }

    applicability_pairs = []
    score_pairs: list[tuple[int, int]] = []
    ordinal_units: dict[Hashable, list[int]] = {}

    reviewer_ids = sorted(
        {reviewer for item_ratings in by_answer.values() for reviewer in item_ratings}
    )

    reviewer_score_maps: dict[str, dict[Hashable, int]] = {
        reviewer: {} for reviewer in reviewer_ids
    }

    for answer_id, item_ratings in by_answer.items():
        reviewers = sorted(item_ratings)
        scores_for_unit = []

        for reviewer in reviewers:
            rating = item_ratings[reviewer]
            if rating["status"] == "scored":
                score = rating["score"]
                if score is None:
                    raise ValueError("A scored dimension has no score")
                _validate_score(score, DEFAULT_CATEGORIES)
                scores_for_unit.append(score)
                reviewer_score_maps[reviewer][answer_id] = score

        if len(scores_for_unit) >= 2:
            ordinal_units[answer_id] = scores_for_unit

        for reviewer_a, reviewer_b in combinations(reviewers, 2):
            a = item_ratings[reviewer_a]
            b = item_ratings[reviewer_b]

            applicability_pairs.append(a["status"] == b["status"])

            if a["status"] == "scored" and b["status"] == "scored":
                score_pairs.append((a["score"], b["score"]))

    applicability_agreement = (
        sum(applicability_pairs) / len(applicability_pairs)
        if applicability_pairs
        else None
    )

    exact_score_agreement = (
        sum(a == b for a, b in score_pairs) / len(score_pairs) if score_pairs else None
    )

    adjacent_score_agreement = (
        sum(abs(a - b) <= 1 for a, b in score_pairs) / len(score_pairs)
        if score_pairs
        else None
    )

    reviewer_pair_kappas = []

    for reviewer_a, reviewer_b in combinations(reviewer_ids, 2):
        result = weighted_cohen_kappa(
            reviewer_score_maps[reviewer_a],
            reviewer_score_maps[reviewer_b],
            weighting="quadratic",
        )
        reviewer_pair_kappas.append(
            {
                "reviewer_a": reviewer_a,
                "reviewer_b": reviewer_b,
                **result,
            }
        )

    alpha = krippendorff_alpha_ordinal(ordinal_units)

    return {
        "dimension_id": dimension_id,
        "reviewers": reviewer_ids,
        "number_of_reviewers": len(reviewer_ids),
        "number_of_answers": len(by_answer),
        "number_of_answers_with_multiple_ratings": sum(
            len(item_ratings) >= 2 for item_ratings in by_answer.values()
        ),
        "applicability_pair_count": len(applicability_pairs),
        "applicability_exact_agreement": applicability_agreement,
        "score_pair_count": len(score_pairs),
        "score_exact_agreement": exact_score_agreement,
        "score_adjacent_agreement": adjacent_score_agreement,
        "krippendorff_alpha_ordinal": alpha,
        "pairwise_weighted_cohen_kappa": reviewer_pair_kappas,
        "interpretation": (
            "Descriptive pilot statistics only. Do not infer reliability "
            "from small or unrepresentative samples."
        ),
    }
