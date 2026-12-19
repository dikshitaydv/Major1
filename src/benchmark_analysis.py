
import pandas as pd

from src.scoring_and_normalization import (
    DBMS_ORDER,
    WORKER_SETTINGS,
    validate_benchmark_summary,
    _min_max_normalize,
    _inverse_normalize,
    _convert_to_five_point_score,
)


def build_benchmark_score_details(summary):
    """
    Produce a transparent breakdown of the existing benchmark
    Performance and Scalability scoring methodology.

    Does not modify benchmark data or scoring formulas.
    """

    data = validate_benchmark_summary(summary)
    wide = data.pivot(index="dbms", columns="threads")
    wide = wide.reindex(DBMS_ORDER)

    details = pd.DataFrame(index=DBMS_ORDER)
    details.index.name = "dbms"

    # Performance components
    throughput = wide["mean_throughput"][WORKER_SETTINGS].mean(axis=1)
    latency = wide["mean_latency"][WORKER_SETTINGS].mean(axis=1)
    p95 = wide["mean_p95"][WORKER_SETTINGS].mean(axis=1)
    p99 = wide["mean_p99"][WORKER_SETTINGS].mean(axis=1)

    details["average_throughput"] = throughput
    details["average_latency"] = latency
    details["average_p95"] = p95
    details["average_p99"] = p99

    details["throughput_normalized"] = _min_max_normalize(throughput)
    details["latency_normalized"] = _inverse_normalize(latency)
    details["p95_normalized"] = _inverse_normalize(p95)
    details["p99_normalized"] = _inverse_normalize(p99)

    details["performance_index"] = details[
        [
            "throughput_normalized",
            "latency_normalized",
            "p95_normalized",
            "p99_normalized",
        ]
    ].mean(axis=1)

    details["performance_score"] = (
        details["performance_index"]
        .apply(_convert_to_five_point_score)
    )

    # Scalability components
    throughput_1 = wide["mean_throughput"][1]
    throughput_2 = wide["mean_throughput"][2]
    throughput_4 = wide["mean_throughput"][4]

    latency_1 = wide["mean_latency"][1]
    latency_2 = wide["mean_latency"][2]
    latency_4 = wide["mean_latency"][4]

    details["throughput_ratio_1to2"] = throughput_2 / throughput_1
    details["throughput_ratio_2to4"] = throughput_4 / throughput_2

    details["latency_growth_1to2"] = latency_2 / latency_1
    details["latency_growth_2to4"] = latency_4 / latency_2

    details["throughput_gain_norm_1to2"] = _min_max_normalize(
        details["throughput_ratio_1to2"]
    )
    details["throughput_gain_norm_2to4"] = _min_max_normalize(
        details["throughput_ratio_2to4"]
    )

    details["latency_growth_norm_1to2"] = _inverse_normalize(
        details["latency_growth_1to2"]
    )
    details["latency_growth_norm_2to4"] = _inverse_normalize(
        details["latency_growth_2to4"]
    )

    details["scalability_index"] = details[
        [
            "throughput_gain_norm_1to2",
            "throughput_gain_norm_2to4",
            "latency_growth_norm_1to2",
            "latency_growth_norm_2to4",
        ]
    ].mean(axis=1)

    details["scalability_score"] = (
        details["scalability_index"]
        .apply(_convert_to_five_point_score)
    )

    return details.reset_index()
