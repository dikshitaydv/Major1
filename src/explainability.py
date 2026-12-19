
import pandas as pd


CRITERION_NAMES = {
    "performance": "Performance",
    "scalability": "Scalability (Concurrency Behaviour)",
    "security": "Security",
    "query_indexing": "Query and Indexing Capabilities",
    "data_model": "Data Model Suitability",
    "cost": "Cost",
}


def generate_recommendation_explanations(
    score_matrix,
    ahp_weights,
    ranking
):
    """
    Generate explanations using uploaded scores,
    Fuzzy AHP weights and Fuzzy TOPSIS ranking.
    """

    required_score_columns = {
        "dbms_id", "criterion_id", "score_1_to_5"
    }

    if not required_score_columns.issubset(score_matrix.columns):
        raise ValueError("Score matrix is missing required columns.")

    weights_df = pd.DataFrame(ahp_weights)

    if not {"criterion_id", "weight"}.issubset(weights_df.columns):
        raise ValueError("AHP weights must contain criterion_id and weight.")

    if not {"dbms_id", "rank", "closeness_coefficient"}.issubset(ranking.columns):
        raise ValueError("TOPSIS ranking is missing required columns.")

    data = score_matrix.copy()

    data["score_1_to_5"] = pd.to_numeric(
        data["score_1_to_5"], errors="raise"
    )

    data = data.merge(
        weights_df[["criterion_id", "weight"]],
        on="criterion_id",
        how="inner"
    )

    data["weighted_score"] = (
        data["score_1_to_5"] * data["weight"]
    )

    explanations = []

    for _, result in ranking.sort_values("rank").iterrows():

        dbms_id = result["dbms_id"]

        dbms_data = data[
            data["dbms_id"] == dbms_id
        ].copy()

        if dbms_data.empty:
            continue

        dbms_data["criterion_name"] = dbms_data[
            "criterion_id"
        ].map(
            lambda x: CRITERION_NAMES.get(
                x,
                x.replace("_", " ").title()
            )
        )

        # Strengths: scores 4 and 5
        strengths = dbms_data[
            dbms_data["score_1_to_5"] >= 4
        ].sort_values(
            "weight",
            ascending=False
        )

        strength_text = [
            f"{row.criterion_name}: score "
            f"{row.score_1_to_5}/5 "
            f"(weight {row.weight:.3f})"
            for row in strengths.itertuples()
        ]

        if not strength_text:
            strength_text = [
                "No criterion received a score of 4 or 5."
            ]

        # Weaknesses: scores 1 and 2
        weaknesses = dbms_data[
            dbms_data["score_1_to_5"] <= 2
        ].sort_values(
            "weight",
            ascending=False
        )

        weakness_text = [
            f"{row.criterion_name}: score "
            f"{row.score_1_to_5}/5 "
            f"(weight {row.weight:.3f})"
            for row in weaknesses.itertuples()
        ]

        if not weakness_text:
            weakness_text = [
                "No criterion received a score of 1 or 2."
            ]

        # Neutral criteria: score 3
        neutral = dbms_data[
            dbms_data["score_1_to_5"] == 3
        ].sort_values(
            "weight",
            ascending=False
        )

        neutral_text = [
            f"{row.criterion_name}: score "
            f"{row.score_1_to_5}/5 "
            f"(weight {row.weight:.3f})"
            for row in neutral.itertuples()
        ]

        if not neutral_text:
            neutral_text = [
                "No criterion received a score of 3."
            ]

        explanations.append({
            "dbms_id": dbms_id,
            "rank": int(result["rank"]),
            "closeness_coefficient": float(
                result["closeness_coefficient"]
            ),
            "strengths": strength_text,
            "weaknesses": weakness_text,
            "neutral": neutral_text,
            "explanation": (
                f"{dbms_id} ranked {int(result['rank'])} "
                f"with a TOPSIS closeness coefficient of "
                f"{float(result['closeness_coefficient']):.4f}. "
                "The ranking is based on its evaluated criterion "
                "scores and the Fuzzy AHP weights."
            )
        })

    return pd.DataFrame(explanations)
