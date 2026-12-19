
import numpy as np
from itertools import combinations


# Linguistic scale:
# Each value is a Triangular Fuzzy Number (l, m, u).
# The modal value is also used for the consistency calculation.

FUZZY_SCALE = {
    "Equal importance": (1, 1, 1),
    "Slightly more important": (1, 2, 3),
    "Moderately more important": (2, 3, 4),
    "Strongly more important": (4, 5, 6),
    "Very strongly more important": (6, 7, 8),
    "Extremely more important": (8, 9, 9)
}

RI_VALUES = {
    1: 0.00,
    2: 0.00,
    3: 0.58,
    4: 0.90,
    5: 1.12,
    6: 1.24,
    7: 1.32,
    8: 1.41,
    9: 1.45,
    10: 1.49
}


def reciprocal_fuzzy(value):
    """Return the reciprocal of a triangular fuzzy number."""
    l, m, u = value
    return (1 / u, 1 / m, 1 / l)


def calculate_fuzzy_ahp(criteria, comparisons):
    """
    Buckley Fuzzy AHP using fuzzy geometric means.

    criteria:
        List of dictionaries containing criterion_id and
        criterion_name.

    comparisons:
        List of dictionaries containing criterion_a,
        criterion_b and judgement.

    Returns fuzzy weights, normalized crisp weights,
    pairwise matrices and consistency information.
    """

    n = len(criteria)

    if n < 2:
        raise ValueError("At least two criteria are required.")

    if n > 10:
        raise ValueError("This implementation supports up to 10 criteria.")

    criterion_ids = [
        item["criterion_id"] for item in criteria
    ]

    if len(set(criterion_ids)) != n:
        raise ValueError("Criterion IDs must be unique.")

    comparison_lookup = {
        (item["criterion_a"], item["criterion_b"]): item["judgement"]
        for item in comparisons
    }

    expected_pairs = list(combinations(criterion_ids, 2))

    if len(comparison_lookup) != len(expected_pairs):
        raise ValueError("Every criterion pair must be compared exactly once.")

    # Initialize fuzzy and crisp pairwise matrices.
    fuzzy_matrix = np.zeros((n, n, 3), dtype=float)
    crisp_matrix = np.ones((n, n), dtype=float)

    for i in range(n):
        fuzzy_matrix[i, i] = (1, 1, 1)

    for i, j in combinations(range(n), 2):

        id_a = criterion_ids[i]
        id_b = criterion_ids[j]

        judgement = comparison_lookup.get((id_a, id_b))

        if judgement is None:
            raise ValueError(
                f"Missing comparison: {id_a} vs {id_b}"
            )

        if judgement == "Equal importance":
            fuzzy_value = FUZZY_SCALE[judgement]
            modal_value = 1.0

        elif judgement.startswith("First criterion"):
            scale_name = judgement.replace(
                "First criterion is ", ""
            )
            fuzzy_value = FUZZY_SCALE[scale_name]
            modal_value = fuzzy_value[1]

        elif judgement.startswith("Second criterion"):
            scale_name = judgement.replace(
                "Second criterion is ", ""
            )
            fuzzy_value = reciprocal_fuzzy(
                FUZZY_SCALE[scale_name]
            )
            modal_value = 1 / FUZZY_SCALE[scale_name][1]

        else:
            raise ValueError(f"Invalid judgement: {judgement}")

        fuzzy_matrix[i, j] = fuzzy_value
        fuzzy_matrix[j, i] = reciprocal_fuzzy(fuzzy_value)

        crisp_matrix[i, j] = modal_value
        crisp_matrix[j, i] = 1 / modal_value

    # Buckley fuzzy geometric mean for each row.
    fuzzy_geometric_means = []

    for i in range(n):
        row = fuzzy_matrix[i]

        lower = np.prod(row[:, 0]) ** (1 / n)
        middle = np.prod(row[:, 1]) ** (1 / n)
        upper = np.prod(row[:, 2]) ** (1 / n)

        fuzzy_geometric_means.append(
            (lower, middle, upper)
        )

    fuzzy_geometric_means = np.array(
        fuzzy_geometric_means,
        dtype=float
    )

    # Normalize fuzzy geometric means.
    total_lower = np.sum(fuzzy_geometric_means[:, 0])
    total_middle = np.sum(fuzzy_geometric_means[:, 1])
    total_upper = np.sum(fuzzy_geometric_means[:, 2])

    fuzzy_weights = []

    for lower, middle, upper in fuzzy_geometric_means:

        normalized = (
            lower / total_upper,
            middle / total_middle,
            upper / total_lower
        )

        fuzzy_weights.append(normalized)

    fuzzy_weights = np.array(fuzzy_weights, dtype=float)

    # Defuzzify each fuzzy weight using its centroid.
    crisp_weights = np.mean(fuzzy_weights, axis=1)

    # Normalize defuzzified weights so that their sum is 1.
    crisp_weights = crisp_weights / np.sum(crisp_weights)

    # Consistency calculation using the modal comparison matrix.
    eigenvalues = np.linalg.eigvals(crisp_matrix)

    lambda_max = float(
        np.max(np.real(eigenvalues))
    )

    consistency_index = (
        (lambda_max - n) / (n - 1)
    )

    random_index = RI_VALUES[n]

    if n <= 2 or random_index == 0:
        consistency_ratio = 0.0
    else:
        consistency_ratio = (
            consistency_index / random_index
        )

    if consistency_ratio <= 0.10:
        consistency_status = "Acceptable"
    else:
        consistency_status = "Inconsistent - Review comparisons"

    weights = []

    for i, criterion in enumerate(criteria):

        weights.append({
            "criterion_id": criterion["criterion_id"],
            "criterion_name": criterion["criterion_name"],
            "fuzzy_weight": [
                float(x) for x in fuzzy_weights[i]
            ],
            "weight": float(crisp_weights[i])
        })

    return {
        "weights": weights,
        "fuzzy_matrix": fuzzy_matrix.tolist(),
        "crisp_matrix": crisp_matrix.tolist(),
        "lambda_max": lambda_max,
        "consistency_index": float(consistency_index),
        "consistency_ratio": float(consistency_ratio),
        "consistency_status": consistency_status,
        "method": "Buckley Fuzzy AHP - Fuzzy Geometric Mean",
        "scale": FUZZY_SCALE
    }
