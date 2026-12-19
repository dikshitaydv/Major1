
import numpy as np
import pandas as pd


# --------------------------------------------------
# 1. TRIANGULAR FUZZY RATING SCALE
# --------------------------------------------------

# Fixed mapping from crisp ratings (1–5) to
# triangular fuzzy numbers (lower, middle, upper).

FUZZY_RATING_SCALE = {
    1: (1, 1, 2),
    2: (1, 2, 3),
    3: (2, 3, 4),
    4: (3, 4, 5),
    5: (4, 5, 5)
}


# --------------------------------------------------
# 2. FUZZY DISTANCE
# --------------------------------------------------

def fuzzy_distance(a, b):
    """
    Vertex distance between two triangular fuzzy numbers.
    """

    return np.sqrt(
        (
            (a[0] - b[0]) ** 2
            + (a[1] - b[1]) ** 2
            + (a[2] - b[2]) ** 2
        ) / 3
    )


# --------------------------------------------------
# 3. FUZZY TOPSIS CALCULATION
# --------------------------------------------------

def calculate_fuzzy_topsis(
    score_matrix,
    ahp_weights,
    criterion_directions=None
):
    """
    Calculate Fuzzy TOPSIS rankings.

    score_matrix:
        DataFrame containing dbms_id, criterion_id,
        score_1_to_5.

    ahp_weights:
        List of dictionaries containing criterion_id
        and normalized Fuzzy AHP weight.

    criterion_directions:
        Dictionary defining benefit or cost criteria.
        Defaults to benefit for all criteria.
    """

    df = score_matrix.copy()

    required_columns = [
        "dbms_id",
        "criterion_id",
        "score_1_to_5"
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Missing required column: {column}"
            )

    if df[required_columns].isnull().any().any():
        raise ValueError(
            "Missing DBMS, criterion or score values."
        )

    df["score_1_to_5"] = pd.to_numeric(
        df["score_1_to_5"],
        errors="coerce"
    )

    if (
        df["score_1_to_5"].isna().any()
        or not df["score_1_to_5"].between(1, 5).all()
    ):
        raise ValueError(
            "All scores must be numeric values between 1 and 5."
        )

    if df.duplicated(
        subset=["dbms_id", "criterion_id"]
    ).any():
        raise ValueError(
            "Duplicate DBMS-criterion combinations found."
        )

    weight_df = pd.DataFrame(ahp_weights)

    if not {
        "criterion_id", "weight"
    }.issubset(weight_df.columns):
        raise ValueError(
            "AHP weights must contain criterion_id and weight."
        )

    if weight_df["criterion_id"].duplicated().any():
        raise ValueError("Duplicate criterion weights found.")

    if (
        weight_df["weight"].isna().any()
        or (weight_df["weight"] < 0).any()
    ):
        raise ValueError("Weights must be non-negative.")

    total_weight = weight_df["weight"].sum()

    if total_weight <= 0:
        raise ValueError("Total weight must be positive.")

    weight_df["weight"] = (
        weight_df["weight"] / total_weight
    )

    criteria = weight_df["criterion_id"].tolist()

    # Ensure every alternative has every criterion.
    expected_count = len(df["dbms_id"].unique()) * len(criteria)

    if len(df) != expected_count:
        raise ValueError(
            "Incomplete score matrix: every DBMS must have "
            "exactly one score for every selected criterion."
        )

    if set(df["criterion_id"]) != set(criteria):
        raise ValueError(
            "Score matrix criteria do not match the AHP criteria."
        )

    if df.groupby("dbms_id")["criterion_id"].nunique().nunique() != 1:
        raise ValueError("Incomplete criterion coverage.")

    pivot = df.pivot(
        index="dbms_id",
        columns="criterion_id",
        values="score_1_to_5"
    ).reindex(columns=criteria)

    if pivot.isnull().any().any():
        raise ValueError("Some DBMS scores are missing.")

    # --------------------------------------------------
    # 4. CONVERT RATINGS INTO FUZZY NUMBERS
    # --------------------------------------------------

    alternatives = pivot.index.tolist()

    fuzzy_matrix = {}

    for dbms_id in alternatives:

        fuzzy_matrix[dbms_id] = {}

        for criterion in criteria:

            score = int(
                pivot.loc[dbms_id, criterion]
            )

            fuzzy_matrix[dbms_id][criterion] = (
                FUZZY_RATING_SCALE[score]
            )

    # --------------------------------------------------
    # 5. NORMALIZATION
    # --------------------------------------------------

    directions = criterion_directions or {}

    normalized_matrix = {}

    for criterion in criteria:

        all_values = [
            fuzzy_matrix[dbms][criterion]
            for dbms in alternatives
        ]

        direction = directions.get(
            criterion, "benefit"
        )

        if direction == "benefit":

            max_upper = max(
                value[2] for value in all_values
            )

            if max_upper == 0:
                raise ValueError(
                    f"Invalid normalization for {criterion}."
                )

            for dbms in alternatives:

                l, m, u = fuzzy_matrix[dbms][criterion]

                normalized_matrix.setdefault(
                    dbms, {}
                )[criterion] = (
                    l / max_upper,
                    m / max_upper,
                    u / max_upper
                )

        elif direction == "cost":

            min_lower = min(
                value[0] for value in all_values
            )

            if min_lower <= 0:
                raise ValueError(
                    f"Invalid cost normalization for {criterion}."
                )

            for dbms in alternatives:

                l, m, u = fuzzy_matrix[dbms][criterion]

                normalized_matrix.setdefault(
                    dbms, {}
                )[criterion] = (
                    min_lower / u,
                    min_lower / m,
                    min_lower / l
                )

        else:
            raise ValueError(
                f"Unknown criterion direction: {direction}"
            )

    # --------------------------------------------------
    # 6. APPLY FUZZY AHP WEIGHTS
    # --------------------------------------------------

    weight_lookup = dict(
        zip(
            weight_df["criterion_id"],
            weight_df["weight"]
        )
    )

    weighted_matrix = {}

    for dbms in alternatives:

        weighted_matrix[dbms] = {}

        for criterion in criteria:

            l, m, u = normalized_matrix[dbms][criterion]

            weight = weight_lookup[criterion]

            weighted_matrix[dbms][criterion] = (
                l * weight,
                m * weight,
                u * weight
            )

    # --------------------------------------------------
    # 7. FUZZY POSITIVE AND NEGATIVE IDEAL SOLUTIONS
    # --------------------------------------------------

    positive_ideal = {}
    negative_ideal = {}

    for criterion in criteria:

        values = [
            weighted_matrix[dbms][criterion]
            for dbms in alternatives
        ]

        positive_ideal[criterion] = (
            max(v[0] for v in values),
            max(v[1] for v in values),
            max(v[2] for v in values)
        )

        negative_ideal[criterion] = (
            min(v[0] for v in values),
            min(v[1] for v in values),
            min(v[2] for v in values)
        )

    # --------------------------------------------------
    # 8. DISTANCES FROM IDEAL SOLUTIONS
    # --------------------------------------------------

    results = []

    for dbms in alternatives:

        distance_positive = 0
        distance_negative = 0

        for criterion in criteria:

            current = weighted_matrix[dbms][criterion]

            distance_positive += fuzzy_distance(
                current,
                positive_ideal[criterion]
            )

            distance_negative += fuzzy_distance(
                current,
                negative_ideal[criterion]
            )

        # --------------------------------------------------
        # 9. CLOSENESS COEFFICIENT
        # --------------------------------------------------

        total_distance = (
            distance_positive + distance_negative
        )

        closeness = (
            distance_negative / total_distance
            if total_distance > 0
            else 0.0
        )

        results.append({
            "dbms_id": dbms,
            "distance_positive": float(distance_positive),
            "distance_negative": float(distance_negative),
            "closeness_coefficient": float(closeness)
        })

    # --------------------------------------------------
    # 10. FINAL RANKING
    # --------------------------------------------------

    results.sort(
        key=lambda item: item["closeness_coefficient"],
        reverse=True
    )

    for rank, item in enumerate(results, start=1):
        item["rank"] = rank

    return {
        "ranking": results,
        "weights": weight_lookup,
        "criteria": criteria,
        "fuzzy_matrix": fuzzy_matrix,
        "weighted_matrix": weighted_matrix,
        "positive_ideal": positive_ideal,
        "negative_ideal": negative_ideal,
        "method": "Fuzzy TOPSIS with Triangular Fuzzy Ratings"
    }
