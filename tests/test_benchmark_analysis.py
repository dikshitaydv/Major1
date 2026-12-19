import pandas as pd

from src.benchmark_analysis import build_benchmark_score_details
from src.scoring_and_normalization import load_benchmark_scores


def test_benchmark_analysis_matches_existing_scores():
    summary = pd.read_csv(
        "data/benchmark_results/application_specific_benchmark_summary_6dbms.csv"
    )

    details = build_benchmark_score_details(summary)
    original = load_benchmark_scores()

    comparison = details.merge(
        original,
        on="dbms",
        suffixes=("_new", "_original")
    )

    assert len(comparison) == 6

    assert (
        comparison["performance_score_new"]
        == comparison["performance_score_original"]
    ).all()

    assert (
        comparison["scalability_score_new"]
        == comparison["scalability_score_original"]
    ).all()