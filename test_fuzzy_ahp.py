
import numpy as np

from src.fuzzy_ahp import (
    calculate_fuzzy_ahp,
    reciprocal_fuzzy
)


CRITERIA = [
    {"criterion_id": "performance", "criterion_name": "Performance"},
    {"criterion_id": "security", "criterion_name": "Security"},
    {"criterion_id": "scalability", "criterion_name": "Scalability"}
]


# TEST 1: Equal importance
comparisons = [
    {
        "criterion_a": "performance",
        "criterion_b": "security",
        "judgement": "Equal importance"
    },
    {
        "criterion_a": "performance",
        "criterion_b": "scalability",
        "judgement": "Equal importance"
    },
    {
        "criterion_a": "security",
        "criterion_b": "scalability",
        "judgement": "Equal importance"
    }
]

result = calculate_fuzzy_ahp(CRITERIA, comparisons)

weights = [item["weight"] for item in result["weights"]]

assert np.allclose(weights, [1/3, 1/3, 1/3])
assert np.isclose(sum(weights), 1.0)
assert result["consistency_status"] == "Acceptable"

print("TEST 1 PASSED: Equal importance")


# TEST 2: Stronger importance for Performance
comparisons = [
    {
        "criterion_a": "performance",
        "criterion_b": "security",
        "judgement": "First criterion is Strongly more important"
    },
    {
        "criterion_a": "performance",
        "criterion_b": "scalability",
        "judgement": "First criterion is Strongly more important"
    },
    {
        "criterion_a": "security",
        "criterion_b": "scalability",
        "judgement": "Equal importance"
    }
]

result = calculate_fuzzy_ahp(CRITERIA, comparisons)

weights = {
    item["criterion_id"]: item["weight"]
    for item in result["weights"]
}

assert weights["performance"] > weights["security"]
assert weights["performance"] > weights["scalability"]
assert np.isclose(sum(weights.values()), 1.0)

print("TEST 2 PASSED: Stronger preference")


# TEST 3: Reciprocal fuzzy calculation
value = (2, 3, 4)

reciprocal = reciprocal_fuzzy(value)

assert np.allclose(
    reciprocal,
    (1/4, 1/3, 1/2)
)

print("TEST 3 PASSED: Reciprocal fuzzy values")


# TEST 4: Pairwise matrix reciprocity
comparisons = [
    {
        "criterion_a": "performance",
        "criterion_b": "security",
        "judgement": "First criterion is Moderately more important"
    },
    {
        "criterion_a": "performance",
        "criterion_b": "scalability",
        "judgement": "First criterion is Moderately more important"
    },
    {
        "criterion_a": "security",
        "criterion_b": "scalability",
        "judgement": "Equal importance"
    }
]

result = calculate_fuzzy_ahp(CRITERIA, comparisons)

matrix = np.array(result["crisp_matrix"])

assert np.allclose(np.diag(matrix), 1.0)
assert np.allclose(matrix * matrix.T, 1.0)

print("TEST 4 PASSED: Pairwise reciprocity")


# TEST 5: Consistency calculation
comparisons = [
    {
        "criterion_a": "performance",
        "criterion_b": "security",
        "judgement": "First criterion is Strongly more important"
    },
    {
        "criterion_a": "performance",
        "criterion_b": "scalability",
        "judgement": "First criterion is Strongly more important"
    },
    {
        "criterion_a": "security",
        "criterion_b": "scalability",
        "judgement": "Equal importance"
    }
]

result = calculate_fuzzy_ahp(CRITERIA, comparisons)

assert result["consistency_ratio"] <= 0.10
assert result["consistency_status"] == "Acceptable"

print("TEST 5 PASSED: Consistency ratio")


# TEST 6: Missing comparison
try:
    calculate_fuzzy_ahp(CRITERIA, comparisons[:2])
    raise AssertionError("Missing comparison was not detected.")

except ValueError:
    print("TEST 6 PASSED: Missing comparison detected")


# TEST 7: Duplicate criterion IDs
duplicate_criteria = [
    {"criterion_id": "performance", "criterion_name": "Performance"},
    {"criterion_id": "performance", "criterion_name": "Security"}
]

try:
    calculate_fuzzy_ahp(duplicate_criteria, [])
    raise AssertionError("Duplicate IDs were not detected.")

except ValueError:
    print("TEST 7 PASSED: Duplicate criterion IDs detected")


print("\nALL FUZZY AHP TESTS PASSED!")

print("\nCalculated weights:")
for item in result["weights"]:
    print(item["criterion_name"], round(item["weight"], 4))
