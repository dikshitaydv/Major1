
import numpy as np
import pandas as pd

from src.fuzzy_topsis import calculate_fuzzy_topsis


# --------------------------------------------------
# TEST DATA
# --------------------------------------------------

def make_score_matrix(scores):
    return pd.DataFrame(scores)


def make_weights(weights):
    return [
        {"criterion_id": criterion, "weight": weight}
        for criterion, weight in weights.items()
    ]


# --------------------------------------------------
# TEST 1: Benefit criterion ranking
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 5},
    {"dbms_id": "dbms_b", "criterion_id": "performance", "score_1_to_5": 3},
    {"dbms_id": "dbms_c", "criterion_id": "performance", "score_1_to_5": 1}
])

weights = make_weights({"performance": 1.0})

result = calculate_fuzzy_topsis(df, weights)

ranking = result["ranking"]

assert ranking[0]["dbms_id"] == "dbms_a"
assert ranking[-1]["dbms_id"] == "dbms_c"
assert ranking[0]["closeness_coefficient"] > ranking[-1]["closeness_coefficient"]

print("TEST 1 PASSED: Benefit criterion ranking")


# --------------------------------------------------
# TEST 2: Cost criterion ranking
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "cost", "score_1_to_5": 5},
    {"dbms_id": "dbms_b", "criterion_id": "cost", "score_1_to_5": 3},
    {"dbms_id": "dbms_c", "criterion_id": "cost", "score_1_to_5": 1}
])

weights = make_weights({"cost": 1.0})

result = calculate_fuzzy_topsis(
    df,
    weights,
    {"cost": "cost"}
)

ranking = result["ranking"]

assert ranking[0]["dbms_id"] == "dbms_c"
assert ranking[-1]["dbms_id"] == "dbms_a"

print("TEST 2 PASSED: Cost criterion ranking")


# --------------------------------------------------
# TEST 3: Multiple criteria and AHP weights
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 5},
    {"dbms_id": "dbms_a", "criterion_id": "security", "score_1_to_5": 3},

    {"dbms_id": "dbms_b", "criterion_id": "performance", "score_1_to_5": 3},
    {"dbms_id": "dbms_b", "criterion_id": "security", "score_1_to_5": 5}
])

weights = make_weights({
    "performance": 0.7,
    "security": 0.3
})

result = calculate_fuzzy_topsis(df, weights)

assert len(result["ranking"]) == 2
assert np.isclose(sum(result["weights"].values()), 1.0)
assert result["criteria"] == ["performance", "security"]

print("TEST 3 PASSED: Multiple criteria and AHP weights")


# --------------------------------------------------
# TEST 4: Weight normalization
# --------------------------------------------------

weights = make_weights({
    "performance": 7,
    "security": 3
})

result = calculate_fuzzy_topsis(df, weights)

assert np.isclose(sum(result["weights"].values()), 1.0)
assert np.isclose(result["weights"]["performance"], 0.7)
assert np.isclose(result["weights"]["security"], 0.3)

print("TEST 4 PASSED: AHP weight normalization")


# --------------------------------------------------
# TEST 5: Identical scores
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 3},
    {"dbms_id": "dbms_b", "criterion_id": "performance", "score_1_to_5": 3},
    {"dbms_id": "dbms_c", "criterion_id": "performance", "score_1_to_5": 3}
])

result = calculate_fuzzy_topsis(
    df,
    make_weights({"performance": 1.0})
)

coefficients = [
    item["closeness_coefficient"]
    for item in result["ranking"]
]

assert all(np.isfinite(value) for value in coefficients)
assert np.allclose(coefficients, [0.0, 0.0, 0.0])

print("TEST 5 PASSED: Identical score edge case")


# --------------------------------------------------
# TEST 6: Invalid score
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 6},
    {"dbms_id": "dbms_b", "criterion_id": "performance", "score_1_to_5": 3}
])

try:
    calculate_fuzzy_topsis(
        df,
        make_weights({"performance": 1.0})
    )
    raise AssertionError("Invalid score was not detected.")

except ValueError:
    print("TEST 6 PASSED: Invalid score detected")


# --------------------------------------------------
# TEST 7: Duplicate DBMS-criterion combination
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 5},
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 4}
])

try:
    calculate_fuzzy_topsis(
        df,
        make_weights({"performance": 1.0})
    )
    raise AssertionError("Duplicate combination was not detected.")

except ValueError:
    print("TEST 7 PASSED: Duplicate combination detected")


# --------------------------------------------------
# TEST 8: Incomplete score matrix
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 5},
    {"dbms_id": "dbms_a", "criterion_id": "security", "score_1_to_5": 4},
    {"dbms_id": "dbms_b", "criterion_id": "performance", "score_1_to_5": 3}
])

try:
    calculate_fuzzy_topsis(
        df,
        make_weights({
            "performance": 0.5,
            "security": 0.5
        })
    )
    raise AssertionError("Incomplete matrix was not detected.")

except ValueError:
    print("TEST 8 PASSED: Incomplete matrix detected")


# --------------------------------------------------
# TEST 9: Invalid criterion direction
# --------------------------------------------------

df = make_score_matrix([
    {"dbms_id": "dbms_a", "criterion_id": "performance", "score_1_to_5": 5},
    {"dbms_id": "dbms_b", "criterion_id": "performance", "score_1_to_5": 3}
])

try:
    calculate_fuzzy_topsis(
        df,
        make_weights({"performance": 1.0}),
        {"performance": "invalid"}
    )
    raise AssertionError("Invalid direction was not detected.")

except ValueError:
    print("TEST 9 PASSED: Invalid criterion direction detected")


# --------------------------------------------------
# TEST 10: Missing required column
# --------------------------------------------------

df = pd.DataFrame([
    {"dbms_id": "dbms_a", "criterion_id": "performance"}
])

try:
    calculate_fuzzy_topsis(
        df,
        make_weights({"performance": 1.0})
    )
    raise AssertionError("Missing column was not detected.")

except ValueError:
    print("TEST 10 PASSED: Missing required column detected")


print("\nALL FUZZY TOPSIS TESTS PASSED!")
