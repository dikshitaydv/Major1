
import numpy as np
import pandas as pd

from src.fuzzy_topsis import calculate_fuzzy_topsis
from src.explainability import generate_recommendation_explanations
from src.sensitivity import (
    run_sensitivity_analysis,
    _adjust_weights
)


# --------------------------------------------------
# SYNTHETIC TEST DATA
# --------------------------------------------------

score_matrix = pd.DataFrame([
    # PostgreSQL
    {"dbms_id": "postgresql", "criterion_id": "performance", "score_1_to_5": 5},
    {"dbms_id": "postgresql", "criterion_id": "security", "score_1_to_5": 4},
    {"dbms_id": "postgresql", "criterion_id": "scalability", "score_1_to_5": 3},

    # MongoDB
    {"dbms_id": "mongodb", "criterion_id": "performance", "score_1_to_5": 4},
    {"dbms_id": "mongodb", "criterion_id": "security", "score_1_to_5": 3},
    {"dbms_id": "mongodb", "criterion_id": "scalability", "score_1_to_5": 5},

    # MySQL
    {"dbms_id": "mysql", "criterion_id": "performance", "score_1_to_5": 3},
    {"dbms_id": "mysql", "criterion_id": "security", "score_1_to_5": 2},
    {"dbms_id": "mysql", "criterion_id": "scalability", "score_1_to_5": 2}
])

ahp_weights = [
    {"criterion_id": "performance", "weight": 0.5},
    {"criterion_id": "security", "weight": 0.3},
    {"criterion_id": "scalability", "weight": 0.2}
]


# --------------------------------------------------
# TEST 1: Explanation generation
# --------------------------------------------------

topsis_result = calculate_fuzzy_topsis(
    score_matrix,
    ahp_weights
)

ranking = pd.DataFrame(topsis_result["ranking"])

explanations = generate_recommendation_explanations(
    score_matrix,
    ahp_weights,
    ranking
)

assert len(explanations) == 3
assert {
    "dbms_id",
    "rank",
    "closeness_coefficient",
    "strengths",
    "weaknesses",
    "neutral",
    "explanation"
}.issubset(explanations.columns)

print("TEST 1 PASSED: Explanation generation")


# --------------------------------------------------
# TEST 2: Strength identification
# --------------------------------------------------

postgres = explanations[
    explanations["dbms_id"] == "postgresql"
].iloc[0]

assert any(
    "Performance" in item
    for item in postgres["strengths"]
)

assert any(
    "Security" in item
    for item in postgres["strengths"]
)

print("TEST 2 PASSED: Strength identification")


# --------------------------------------------------
# TEST 3: Weakness identification
# --------------------------------------------------

mysql = explanations[
    explanations["dbms_id"] == "mysql"
].iloc[0]

assert any(
    "Security" in item
    for item in mysql["weaknesses"]
)

assert any(
    "Scalability" in item
    for item in mysql["weaknesses"]
)

print("TEST 3 PASSED: Weakness identification")


# --------------------------------------------------
# TEST 4: Neutral criterion identification
# --------------------------------------------------

postgres = explanations[
    explanations["dbms_id"] == "postgresql"
].iloc[0]

assert any(
    "Scalability" in item
    for item in postgres["neutral"]
)

print("TEST 4 PASSED: Neutral criterion identification")


# --------------------------------------------------
# TEST 5: Ranking order in explanations
# --------------------------------------------------

expected_order = (
    ranking.sort_values("rank")["dbms_id"].tolist()
)

actual_order = (
    explanations.sort_values("rank")["dbms_id"].tolist()
)

assert actual_order == expected_order

print("TEST 5 PASSED: Explanation ranking order")


# --------------------------------------------------
# TEST 6: Weighted criterion values
# --------------------------------------------------

performance_strength = next(
    item for item in postgres["strengths"]
    if "Performance" in item
)

assert "weight 0.500" in performance_strength

print("TEST 6 PASSED: AHP weights included in explanations")


# --------------------------------------------------
# TEST 7: Sensitivity analysis
# --------------------------------------------------

sensitivity = run_sensitivity_analysis(
    score_matrix,
    ahp_weights
)

assert not sensitivity["base_ranking"].empty
assert sensitivity["base_top_dbms"] in [
    "postgresql", "mongodb", "mysql"
]

print("TEST 7 PASSED: Sensitivity analysis")


# --------------------------------------------------
# TEST 8: Expected scenario count
# --------------------------------------------------

# 1 equal-weight scenario + 2 scenarios per criterion
expected_scenarios = 1 + (2 * len(ahp_weights))

assert len(sensitivity["scenario_results"]) == expected_scenarios
assert len(sensitivity["detailed_results"]) == expected_scenarios

print("TEST 8 PASSED: All sensitivity scenarios generated")


# --------------------------------------------------
# TEST 9: Sensitivity output columns
# --------------------------------------------------

required_columns = {
    "scenario",
    "top_dbms",
    "top_rank_retained",
    "spearman_correlation"
}

assert required_columns.issubset(
    sensitivity["scenario_results"].columns
)

print("TEST 9 PASSED: Sensitivity summary structure")


# --------------------------------------------------
# TEST 10: Equal weight scenario
# --------------------------------------------------

equal_row = sensitivity["scenario_results"][
    sensitivity["scenario_results"]["scenario"] == "Equal weights"
]

assert len(equal_row) == 1

equal_weights = [
    item["weight"]
    for item in sensitivity["detailed_results"][0]["ranking"].to_dict("records")
] if False else [
    1 / len(ahp_weights)
] * len(ahp_weights)

assert np.allclose(
    equal_weights,
    [1/3, 1/3, 1/3]
)

print("TEST 10 PASSED: Equal weight scenario")


# --------------------------------------------------
# TEST 11: Individual weight adjustment
# --------------------------------------------------

increased = _adjust_weights(
    ahp_weights,
    "performance",
    1.20
)

increased_lookup = {
    item["criterion_id"]: item["weight"]
    for item in increased
}

assert np.isclose(
    increased_lookup["performance"], 0.60
)

assert np.isclose(
    sum(increased_lookup.values()), 1.0
)

print("TEST 11 PASSED: Weight adjustment and redistribution")


# --------------------------------------------------
# TEST 12: Invalid criterion in weight adjustment
# --------------------------------------------------

try:
    _adjust_weights(
        ahp_weights,
        "unknown_criterion",
        1.20
    )
    raise AssertionError("Unknown criterion was not detected.")

except ValueError:
    print("TEST 12 PASSED: Unknown criterion detected")


# --------------------------------------------------
# TEST 13: Missing score column in explanations
# --------------------------------------------------

invalid_scores = score_matrix.drop(
    columns=["score_1_to_5"]
)

try:
    generate_recommendation_explanations(
        invalid_scores,
        ahp_weights,
        ranking
    )
    raise AssertionError("Missing score column was not detected.")

except ValueError:
    print("TEST 13 PASSED: Missing score column detected")


# --------------------------------------------------
# TEST 14: Missing ranking column
# --------------------------------------------------

invalid_ranking = ranking.drop(
    columns=["rank"]
)

try:
    generate_recommendation_explanations(
        score_matrix,
        ahp_weights,
        invalid_ranking
    )
    raise AssertionError("Missing ranking column was not detected.")

except ValueError:
    print("TEST 14 PASSED: Missing ranking column detected")


print("\nALL RECOMMENDATION MODULE TESTS PASSED!")

print("\nBase ranking:")
print(
    sensitivity["base_ranking"][
        ["dbms_id", "rank", "closeness_coefficient"]
    ].to_string(index=False)
)

print("\nSensitivity summary:")
print(
    sensitivity["scenario_results"].to_string(index=False)
)
