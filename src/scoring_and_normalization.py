from pathlib import Path
import pandas as pd
import numpy as np


DBMS_ORDER = [
    "PostgreSQL",
    "MongoDB",
    "MySQL",
    "Couchbase",
    "Cassandra",
    "MariaDB",
]

WORKER_SETTINGS = [1, 2, 4]

CRITERIA = [
    "Performance",
    "Scalability (Concurrency Behaviour)",
    "Security",
    "Query and Indexing Capabilities",
    "Data Model Suitability",
    "Cost",
]

REQUIRED_COLUMNS = [
    "dbms",
    "threads",
    "mean_throughput",
    "mean_latency",
    "mean_p95",
    "mean_p99",
    "total_operations",
    "successful_operations",
    "failed_operations",
]


def _min_max_normalize(values):
    """Normalize values between 0 and 1."""
    values = pd.Series(values, dtype=float)

    minimum = values.min()
    maximum = values.max()

    if np.isclose(maximum, minimum):
        return pd.Series(0.5, index=values.index)

    return (values - minimum) / (maximum - minimum)


def _inverse_normalize(values):
    """Normalize so that lower original values receive higher scores."""
    return _min_max_normalize(-pd.Series(values, dtype=float))


def _convert_to_five_point_score(index):
    """Convert a normalized 0-1 index into an integer score from 1 to 5."""
    return int(round(1 + 4 * float(index)))


def validate_benchmark_summary(summary):
    """Check that the benchmark summary contains the expected data."""

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in summary.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Benchmark summary is missing columns: {missing_columns}"
        )

    data = summary.copy()

    if data[REQUIRED_COLUMNS].isnull().any().any():
        raise ValueError("Benchmark summary contains missing required values.")

    if set(data["dbms"].unique()) != set(DBMS_ORDER):
        raise ValueError("Benchmark summary does not contain exactly the six expected DBMS.")

    if set(data["threads"].unique()) != set(WORKER_SETTINGS):
        raise ValueError("Expected worker settings are 1, 2 and 4.")

    if data.duplicated(subset=["dbms", "threads"]).any():
        raise ValueError("Duplicate DBMS and worker-setting combinations found.")

    expected_rows = len(DBMS_ORDER) * len(WORKER_SETTINGS)

    if len(data) != expected_rows:
        raise ValueError(
            f"Expected {expected_rows} summary rows, found {len(data)}."
        )

    numeric_columns = [
        "mean_throughput",
        "mean_latency",
        "mean_p95",
        "mean_p99",
        "total_operations",
        "successful_operations",
        "failed_operations",
    ]

    for column in numeric_columns:
        data[column] = pd.to_numeric(data[column], errors="raise")

        if not np.isfinite(data[column]).all():
            raise ValueError(f"Invalid numeric values found in {column}.")

    if (data[["mean_throughput", "mean_latency", "mean_p95", "mean_p99"]] <= 0).any().any():
        raise ValueError("Throughput and latency values must be positive.")

    if (data["failed_operations"] != 0).any():
        raise ValueError(
            "Failed operations were found. Review benchmark correctness before scoring."
        )

    return data


def calculate_benchmark_scores(summary):
    """
    Calculate relative Performance and Scalability scores.

    Performance:
      Equal-weight normalized throughput, inverse mean latency,
      inverse p95 latency and inverse p99 latency.

    Scalability:
      Equal-weight normalized throughput ratios (1->2 and 2->4 workers)
      and inverse latency-growth ratios (1->2 and 2->4 workers).

    Scores are relative to the six DBMS in the supplied benchmark.
    """

    data = validate_benchmark_summary(summary)

    wide = data.pivot(index="dbms", columns="threads")

    wide = wide.reindex(DBMS_ORDER)

    # ---------------- PERFORMANCE ----------------

    performance = pd.DataFrame(index=DBMS_ORDER)

    performance["mean_throughput_avg"] = (
        wide["mean_throughput"][WORKER_SETTINGS].mean(axis=1)
    )

    performance["mean_latency_avg"] = (
        wide["mean_latency"][WORKER_SETTINGS].mean(axis=1)
    )

    performance["mean_p95_avg"] = (
        wide["mean_p95"][WORKER_SETTINGS].mean(axis=1)
    )

    performance["mean_p99_avg"] = (
        wide["mean_p99"][WORKER_SETTINGS].mean(axis=1)
    )

    performance["throughput_norm"] = _min_max_normalize(
        performance["mean_throughput_avg"]
    )

    performance["latency_norm"] = _inverse_normalize(
        performance["mean_latency_avg"]
    )

    performance["p95_norm"] = _inverse_normalize(
        performance["mean_p95_avg"]
    )

    performance["p99_norm"] = _inverse_normalize(
        performance["mean_p99_avg"]
    )

    performance["performance_index"] = performance[
        ["throughput_norm", "latency_norm", "p95_norm", "p99_norm"]
    ].mean(axis=1)

    performance["performance_score"] = (
        performance["performance_index"]
        .apply(_convert_to_five_point_score)
    )

    # ---------------- SCALABILITY ----------------

    scalability = pd.DataFrame(index=DBMS_ORDER)

    scalability["throughput_ratio_1to2"] = (
        wide["mean_throughput"][2] / wide["mean_throughput"][1]
    )

    scalability["throughput_ratio_2to4"] = (
        wide["mean_throughput"][4] / wide["mean_throughput"][2]
    )

    scalability["latency_growth_1to2"] = (
        wide["mean_latency"][2] / wide["mean_latency"][1]
    )

    scalability["latency_growth_2to4"] = (
        wide["mean_latency"][4] / wide["mean_latency"][2]
    )

    scalability["throughput_gain_norm_1to2"] = _min_max_normalize(
        scalability["throughput_ratio_1to2"]
    )

    scalability["throughput_gain_norm_2to4"] = _min_max_normalize(
        scalability["throughput_ratio_2to4"]
    )

    scalability["latency_growth_norm_1to2"] = _inverse_normalize(
        scalability["latency_growth_1to2"]
    )

    scalability["latency_growth_norm_2to4"] = _inverse_normalize(
        scalability["latency_growth_2to4"]
    )

    scalability["scalability_index"] = scalability[
        [
            "throughput_gain_norm_1to2",
            "throughput_gain_norm_2to4",
            "latency_growth_norm_1to2",
            "latency_growth_norm_2to4",
        ]
    ].mean(axis=1)

    scalability["scalability_score"] = (
        scalability["scalability_index"]
        .apply(_convert_to_five_point_score)
    )

    # ---------------- COMBINED RESULT ----------------

    result = pd.DataFrame(index=DBMS_ORDER)

    result.index.name = "dbms"

    result["performance_index"] = performance["performance_index"]
    result["performance_score"] = performance["performance_score"]

    result["scalability_index"] = scalability["scalability_index"]
    result["scalability_score"] = scalability["scalability_score"]

    return result.reset_index()


def build_score_matrix(benchmark_scores=None):
    """
    Return the complete six-criterion score matrix.

    Scores are loaded from the verified evaluation workbook.
    Benchmark-derived scores are cross-checked against the
    existing benchmark calculations.
    """
    return load_complete_score_matrix()


def load_benchmark_scores(file_path=None):
    """Load the repository benchmark summary and calculate scores."""

    if file_path is None:
        file_path = (
            Path(__file__).resolve().parent.parent
            / "data"
            / "benchmark_results"
            / "application_specific_benchmark_summary_6dbms.csv"
        )

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Benchmark summary file not found: {file_path}"
        )

    summary = pd.read_csv(file_path)

    return calculate_benchmark_scores(summary)



def load_complete_score_matrix(workbook_path=None):
    """
    Load all six criterion scores from the verified evaluation workbook.

    Performance and Scalability are cross-checked against the existing
    benchmark scoring implementation. The other four scores are loaded
    from the documented workbook.
    """

    if workbook_path is None:
        workbook_path = (
            Path(__file__).resolve().parent.parent
            / "data"
            / "evaluation"
            / "DBMS_6_Criteria_Evaluation_Workbook.xlsx"
        )

    workbook_path = Path(workbook_path)

    if not workbook_path.exists():
        raise FileNotFoundError(
            f"Evaluation workbook not found: {workbook_path}"
        )

    matrix = pd.read_excel(
        workbook_path,
        sheet_name="Score_Matrix"
    )

    required_columns = ["DBMS"] + CRITERIA

    missing = [
        column for column in required_columns
        if column not in matrix.columns
    ]

    if missing:
        raise ValueError(
            f"Workbook score matrix is missing columns: {missing}"
        )

    matrix = matrix[required_columns].copy()

    if matrix["DBMS"].duplicated().any():
        raise ValueError("Duplicate DBMS entries found in the workbook.")

    if set(matrix["DBMS"]) != set(DBMS_ORDER):
        raise ValueError(
            "Workbook must contain exactly the six expected DBMS."
        )

    matrix = matrix.set_index("DBMS").reindex(DBMS_ORDER)
    matrix.index.name = "DBMS"
    matrix = matrix.reset_index()

    for criterion in CRITERIA:
        matrix[criterion] = pd.to_numeric(
            matrix[criterion], errors="raise"
        )

        if matrix[criterion].isnull().any():
            raise ValueError(
                f"Missing scores found for criterion: {criterion}"
            )

        if not matrix[criterion].between(1, 5).all():
            raise ValueError(
                f"Scores for {criterion} must be between 1 and 5."
            )

        if not np.equal(
            matrix[criterion],
            np.floor(matrix[criterion])
        ).all():
            raise ValueError(
                f"Scores for {criterion} must be integers."
            )

    # Verify benchmark-derived scores without recalculating or changing them.
    benchmark = load_benchmark_scores().set_index("dbms")

    for dbms in DBMS_ORDER:
        if matrix.loc[
            matrix["DBMS"] == dbms, "Performance"
        ].iloc[0] != benchmark.loc[dbms, "performance_score"]:
            raise ValueError(
                f"Performance score mismatch for {dbms}."
            )

        if matrix.loc[
            matrix["DBMS"] == dbms,
            "Scalability (Concurrency Behaviour)"
        ].iloc[0] != benchmark.loc[dbms, "scalability_score"]:
            raise ValueError(
                f"Scalability score mismatch for {dbms}."
            )

    return matrix


# --------------------------------------------------
# Jia's score matrix validation
# --------------------------------------------------

DBMS_IDS = [
    "postgresql",
    "mongodb",
    "mysql",
    "couchbase",
    "cassandra",
    "mariadb",
]

SCORE_MATRIX_REQUIRED_COLUMNS = [
    "dbms_id",
    "criterion_id",
    "score_1_to_5",
    "evidence_url",
    "justification"
]


def validate_score_matrix(dataframe, selected_criteria):
    """
    Validate the uploaded DBMS score matrix.

    Checks required columns, DBMS-criterion combinations,
    duplicates, score range and evidence fields.
    """

    errors = []
    df = dataframe.copy()

    missing_columns = [
        column for column in SCORE_MATRIX_REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        return {
            "valid": False,
            "errors": [
                f"Missing required columns: {', '.join(missing_columns)}"
            ],
            "data": None
        }

    for column in [
        "dbms_id",
        "criterion_id",
        "evidence_url",
        "justification"
    ]:
        df[column] = df[column].fillna("").astype(str).str.strip()
    invalid_dbms = sorted(
        set(df["dbms_id"]) - set(DBMS_IDS)
    )

    if invalid_dbms:
        errors.append(
            f"Unknown DBMS identifiers: {', '.join(invalid_dbms)}"
        )

    selected_ids = [
        item["criterion_id"] for item in selected_criteria
    ]

    valid_criterion_ids = {
        "performance",
        "scalability",
        "security",
        "query_indexing",
        "data_model",
        "cost"
    }

    invalid_criteria = sorted(
        set(df["criterion_id"]) - valid_criterion_ids
    )

    if invalid_criteria:
        errors.append(
            "The file contains unknown criteria: "
            + ", ".join(invalid_criteria)
        )


    duplicates = df[
        df.duplicated(
            subset=["dbms_id", "criterion_id"],
            keep=False
        )
    ]

    if not duplicates.empty:
        errors.append(
            "Duplicate DBMS-criterion combinations were found."
        )

    df["score_1_to_5"] = pd.to_numeric(
        df["score_1_to_5"],
        errors="coerce"
    )

    invalid_scores = (
        df["score_1_to_5"].isna()
        | (df["score_1_to_5"] < 1)
        | (df["score_1_to_5"] > 5)
    )

    if invalid_scores.any():
        errors.append(
            "Every score must be a number between 1 and 5."
        )

    if (df["evidence_url"] == "").any():
        errors.append(
            "Evidence URL is missing for one or more scores."
        )

    if (df["justification"] == "").any():
        errors.append(
            "Justification is missing for one or more scores."
        )

    expected_pairs = {
        (dbms_id, criterion_id)
        for dbms_id in DBMS_IDS
        for criterion_id in selected_ids
    }

    actual_pairs = set(
        zip(df["dbms_id"], df["criterion_id"])
    )

    missing_pairs = expected_pairs - actual_pairs

    if missing_pairs:
        errors.append(
            f"{len(missing_pairs)} required DBMS-criterion "
            "combinations are missing."
        )

    if errors:
        return {
            "valid": False,
            "errors": errors,
            "data": None
        }

    df = df[
        df["criterion_id"].isin(selected_ids)
    ].copy()

    return {
        "valid": True,
        "errors": [],
        "data": df
    }
