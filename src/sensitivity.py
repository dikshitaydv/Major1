
import pandas as pd

from src.fuzzy_topsis import calculate_fuzzy_topsis



def _get_rankings(result):
    """Extract the ranking DataFrame from a TOPSIS result."""

    ranking = result["ranking"]

    if not isinstance(ranking, pd.DataFrame):
        ranking = pd.DataFrame(ranking)

    ranking = ranking.sort_values("rank").reset_index(drop=True)

    return ranking



def _spearman_rank_correlation(base_ranking, new_ranking):
    """Calculate Spearman rank correlation between two rankings."""

    base = base_ranking.set_index("dbms_id")["rank"]
    new = new_ranking.set_index("dbms_id")["rank"]

    common = base.index.intersection(new.index)

    if len(common) < 2:
        return None

    return float(
        base.loc[common].corr(
            new.loc[common],
            method="spearman"
        )
    )


def _adjust_weights(weights, changed_criterion, factor):
    """
    Increase or decrease one criterion weight.
    Redistribute the remaining weight proportionally
    across the other criteria.
    """

    adjusted = [dict(item) for item in weights]

    original = {
        item["criterion_id"]: float(item["weight"])
        for item in adjusted
    }

    if changed_criterion not in original:
        raise ValueError("Unknown criterion in sensitivity analysis.")

    old_weight = original[changed_criterion]
    new_weight = old_weight * factor

    other_total = sum(
        value for key, value in original.items()
        if key != changed_criterion
    )

    if other_total <= 0:
        raise ValueError("Cannot redistribute the other criterion weights.")

    remaining = 1.0 - new_weight

    if remaining < 0:
        raise ValueError("Adjusted weight cannot exceed 1.")

    for item in adjusted:
        criterion = item["criterion_id"]

        if criterion == changed_criterion:
            item["weight"] = new_weight
        else:
            item["weight"] = (
                original[criterion] / other_total
            ) * remaining

    return adjusted


def run_sensitivity_analysis(
    score_matrix,
    ahp_weights,
    criterion_directions=None
):
    """
    Compare the original ranking with:
    1. Equal criterion weights.
    2. Each criterion increased by 20%.
    3. Each criterion decreased by 20%.
    """

    if not ahp_weights:
        raise ValueError("AHP weights are required.")

    base_weights = [dict(item) for item in ahp_weights]

    total_weight = sum(
        float(item["weight"]) for item in base_weights
    )

    if total_weight <= 0:
        raise ValueError("Total AHP weight must be positive.")

    base_weights = [
        {
            **item,
            "weight": float(item["weight"]) / total_weight
        }
        for item in base_weights
    ]

    base_result = calculate_fuzzy_topsis(
        score_matrix,
        base_weights,
        criterion_directions
    )

    base_ranking = _get_rankings(base_result)
    base_top_dbms = base_ranking.iloc[0]["dbms_id"]

    scenarios = []

    def evaluate_scenario(name, weights):
        result = calculate_fuzzy_topsis(
            score_matrix,
            weights,
            criterion_directions
        )

        new_ranking = _get_rankings(result)

        scenarios.append({
            "scenario": name,
            "top_dbms": new_ranking.iloc[0]["dbms_id"],
            "top_rank_retained": (
                new_ranking.iloc[0]["dbms_id"] == base_top_dbms
            ),
            "spearman_correlation": _spearman_rank_correlation(
                base_ranking,
                new_ranking
            ),
            "ranking": new_ranking
        })

    # Scenario 1: Equal weights.
    number_of_criteria = len(base_weights)

    equal_weights = [
        {
            **item,
            "weight": 1 / number_of_criteria
        }
        for item in base_weights
    ]

    evaluate_scenario("Equal weights", equal_weights)

    # Scenarios 2 and 3: Change one criterion at a time.
    for item in base_weights:
        criterion = item["criterion_id"]

        increased = _adjust_weights(
            base_weights, criterion, 1.20
        )

        decreased = _adjust_weights(
            base_weights, criterion, 0.80
        )

        evaluate_scenario(
            f"{criterion}: increased by 20%",
            increased
        )

        evaluate_scenario(
            f"{criterion}: decreased by 20%",
            decreased
        )

    summary = pd.DataFrame([
        {
            "scenario": item["scenario"],
            "top_dbms": item["top_dbms"],
            "top_rank_retained": item["top_rank_retained"],
            "spearman_correlation": item["spearman_correlation"]
        }
        for item in scenarios
    ])

    return {
        "base_ranking": base_ranking,
        "base_top_dbms": base_top_dbms,
        "scenario_results": summary,
        "detailed_results": scenarios
    }
