import pandas as pd

from src.scoring_and_normalization import validate_score_matrix
from src.fuzzy_topsis import calculate_fuzzy_topsis
from src.explainability import generate_recommendation_explanations
from src.sensitivity import run_sensitivity_analysis


def test_verified_workbook_scores_pass_recommendation_pipeline():
    score_matrix = pd.read_csv(
        "data/benchmark_results/dbms_score_matrix_verified.csv"
    )

    selected_criteria = [
        {"criterion_id": "performance", "criterion_name": "Performance"},
        {"criterion_id": "scalability", "criterion_name": "Scalability"},
        {"criterion_id": "security", "criterion_name": "Security"},
        {"criterion_id": "query_indexing", "criterion_name": "Query and Indexing Capabilities"},
        {"criterion_id": "data_model", "criterion_name": "Data Model Suitability"},
        {"criterion_id": "cost", "criterion_name": "Cost"},
    ]

    validation = validate_score_matrix(
        score_matrix,
        selected_criteria
    )

    assert validation["valid"] is True
    assert validation["data"].shape == (36, 7)

    weights = [
        {"criterion_id": item["criterion_id"], "weight": 1 / 6}
        for item in selected_criteria
    ]

    directions = {
        item["criterion_id"]: "benefit"
        for item in selected_criteria
    }

    topsis_result = calculate_fuzzy_topsis(
        validation["data"],
        weights,
        directions
    )

    ranking = pd.DataFrame(topsis_result["ranking"])

    assert len(ranking) == 6
    assert ranking["rank"].tolist() == [1, 2, 3, 4, 5, 6]

    explanations = generate_recommendation_explanations(
        validation["data"],
        weights,
        ranking
    )

    assert len(explanations) == 6

    sensitivity = run_sensitivity_analysis(
        validation["data"],
        weights,
        directions
    )

    assert len(sensitivity["scenario_results"]) == 13
