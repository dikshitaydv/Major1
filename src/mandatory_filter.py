
DBMS_CATALOGUE = {
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "sql_server": "Microsoft SQL Server",
    "mongodb": "MongoDB",
    "couchbase": "Couchbase",
    "cassandra": "Apache Cassandra",
    "influxdb": "InfluxDB"
}

REQUIREMENT_MAP = {
    "Self-hosted deployment must be supported": {
        "id": "self_hosted",
        "description": "Support for self-hosted or on-premises deployment"
    },
    "Time-series data support is required": {
        "id": "time_series",
        "description": "Ability to store and retrieve time-series data"
    },
    "Relational transactions are required": {
        "id": "relational_transactions",
        "description": "Support for required relational transaction operations"
    },
    "Document storage is required": {
        "id": "document_storage",
        "description": "Support for document-oriented data storage"
    },
    "Role-based access control is required": {
        "id": "role_based_access",
        "description": "Support for role-based access control"
    },
    "Encryption support is required": {
        "id": "encryption",
        "description": "Support for required data encryption capabilities"
    }
}

VALID_STATUSES = {"Pass", "Fail", "Unknown"}


def evaluate_eligibility(profile, evidence_records=None):
    """
    Evaluate DBMS alternatives against mandatory requirements.

    evidence_records must contain documented capability checks.
    Missing evidence is always treated as Unknown.
    """

    evidence_records = evidence_records or []

    mandatory_labels = profile.get("mandatory_requirements", [])

    selected_requirements = [
        REQUIREMENT_MAP[label]
        for label in mandatory_labels
        if label in REQUIREMENT_MAP
    ]

    results = []

    for dbms_id, dbms_name in DBMS_CATALOGUE.items():

        checks = []

        for requirement in selected_requirements:

            matching_record = next(
                (
                    record for record in evidence_records
                    if record.get("dbms_id") == dbms_id
                    and record.get("requirement_id") == requirement["id"]
                ),
                None
            )

            if matching_record is None:
                status = "Unknown"
                explanation = "No verified evidence is available yet."
                evidence_reference = None

            else:
                supplied_status = matching_record.get("status", "Unknown")

                status = (
                    supplied_status
                    if supplied_status in VALID_STATUSES
                    else "Unknown"
                )

                explanation = matching_record.get(
                    "explanation",
                    "No explanation supplied."
                )

                evidence_reference = matching_record.get(
                    "evidence_reference"
                )

            checks.append({
                "requirement_id": requirement["id"],
                "requirement": requirement["description"],
                "status": status,
                "explanation": explanation,
                "evidence_reference": evidence_reference
            })

        failed_checks = [
            check for check in checks
            if check["status"] == "Fail"
        ]

        unknown_checks = [
            check for check in checks
            if check["status"] == "Unknown"
        ]

        if failed_checks:
            overall_status = "Excluded"
            reason = "At least one mandatory requirement has a verified failure."

        elif unknown_checks:
            overall_status = "Retained - Verification Pending"
            reason = "No verified failure; some mandatory requirements remain unknown."

        else:
            overall_status = "Eligible"
            reason = "All selected mandatory requirements passed."

        results.append({
            "dbms_id": dbms_id,
            "dbms_name": dbms_name,
            "status": overall_status,
            "reason": reason,
            "checks": checks,
            "failed_requirement_ids": [
                check["requirement_id"] for check in failed_checks
            ]
        })

    return results
