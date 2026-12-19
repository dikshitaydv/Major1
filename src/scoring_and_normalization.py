
import pandas as pd

DBMS_IDS = [
    "postgresql",
    "mysql",
    "sql_server",
    "mongodb",
    "couchbase",
    "cassandra",
    "influxdb"
]

REQUIRED_COLUMNS = [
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

    # Check required columns.
    missing_columns = [
        column for column in REQUIRED_COLUMNS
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

    # Clean text fields.
    for column in [
        "dbms_id",
        "criterion_id",
        "evidence_url",
        "justification"
    ]:
        df[column] = df[column].fillna("").astype(str).str.strip()

    # Check DBMS identifiers.
    invalid_dbms = sorted(
        set(df["dbms_id"]) - set(DBMS_IDS)
    )

    if invalid_dbms:
        errors.append(
            f"Unknown DBMS identifiers: {', '.join(invalid_dbms)}"
        )

    # Check selected criterion identifiers.
    selected_ids = [
        item["criterion_id"] for item in selected_criteria
    ]

    invalid_criteria = sorted(
        set(df["criterion_id"]) - set(selected_ids)
    )

    if invalid_criteria:
        errors.append(
            "The file contains criteria that were not selected: "
            + ", ".join(invalid_criteria)
        )

    # Check duplicate DBMS-criterion combinations.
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

    # Check numeric scores.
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

    # Check evidence and justification.
    if (df["evidence_url"] == "").any():
        errors.append(
            "Evidence URL is missing for one or more scores."
        )

    if (df["justification"] == "").any():
        errors.append(
            "Justification is missing for one or more scores."
        )

    # Check all required DBMS-criterion combinations.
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

    # Keep only the selected criteria for the current evaluation.
    df = df[
        df["criterion_id"].isin(selected_ids)
    ].copy()

    return {
        "valid": True,
        "errors": [],
        "data": df
    }
