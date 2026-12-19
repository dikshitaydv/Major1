
from datetime import datetime


def build_application_profile(answers):
    """Convert questionnaire answers into a structured profile."""

    data_types = answers.get("data_types", [])
    workload = answers.get("workload", [])

    # Identify the dominant data model from the selected data types.
    if "Time-series / sensor data" in data_types:
        dominant_data_model = "Time-series"
    elif "Unstructured data" in data_types:
        dominant_data_model = "Document / Unstructured"
    elif "Structured relational data" in data_types:
        dominant_data_model = "Relational"
    else:
        dominant_data_model = "Unknown"

    # Derive workload characteristics.
    if "Read-heavy" in workload:
        workload_type = "Read-heavy"
    elif "Write-heavy" in workload:
        workload_type = "Write-heavy"
    elif "Balanced read and write" in workload:
        workload_type = "Balanced"
    else:
        workload_type = "Unknown"

    latency_sensitive = (
        answers.get("latency_requirement") in
        ["Very low (real-time)", "Low"]
    )

    concurrency = answers.get("concurrent_users")

    if concurrency is None:
        concurrency_category = "Unknown"
    elif concurrency <= 10:
        concurrency_category = "Low"
    elif concurrency <= 100:
        concurrency_category = "Moderate"
    else:
        concurrency_category = "High"

    profile = {
        "application_type": answers.get("application_type"),
        "data_types": data_types,
        "data_volume": answers.get("data_volume"),
        "estimated_records": answers.get("estimated_records"),
        "workload": workload,
        "workload_type": workload_type,
        "dominant_data_model": dominant_data_model,
        "latency": answers.get("latency_requirement"),
        "latency_sensitive": latency_sensitive,
        "concurrency": concurrency,
        "concurrency_category": concurrency_category,
        "security": answers.get("security_requirements", []),
        "deployment": answers.get("deployment"),
        "budget": answers.get("budget"),
        "mandatory_requirements": answers.get(
            "mandatory_requirements", []
        ),
        "additional_notes": answers.get("additional_notes", ""),
        "unknown_fields": [
            key for key, value in answers.items()
            if value is None or value == [] or value == ""
        ],
        "original_answers": answers,
        "created_at": datetime.now().isoformat()
    }

    return profile
