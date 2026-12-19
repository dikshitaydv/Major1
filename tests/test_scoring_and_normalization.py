from src.scoring_and_normalization import (
    DBMS_ORDER,
    load_benchmark_scores,
    build_score_matrix,
)

from src.scoring_and_normalization import load_complete_score_matrix

def test_benchmark_scores_cover_all_six_dbms():
    scores = load_benchmark_scores()
    assert set(scores["dbms"]) == set(DBMS_ORDER)
    assert len(scores) == 6


def test_scores_are_within_one_to_five():
    scores = load_benchmark_scores()

    for column in ["performance_score", "scalability_score"]:
        assert scores[column].between(1, 5).all()


def test_score_matrix_has_all_six_criteria():
    scores = load_benchmark_scores()
    matrix = build_score_matrix(scores)

    assert len(matrix) == 6
    assert "Performance" in matrix.columns
    assert "Scalability (Concurrency Behaviour)" in matrix.columns


def test_complete_score_matrix_loads_all_six_criteria():
    matrix = load_complete_score_matrix()

    assert matrix.shape == (6, 7)
    assert set(matrix["DBMS"]) == set(DBMS_ORDER)

    criteria = [
        "Performance",
        "Scalability (Concurrency Behaviour)",
        "Security",
        "Query and Indexing Capabilities",
        "Data Model Suitability",
        "Cost",
    ]

    assert matrix[criteria].notnull().all().all()
    assert matrix[criteria].apply(
        lambda column: column.between(1, 5).all()
    ).all()