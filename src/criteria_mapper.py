
CRITERIA = {
    "performance": "Performance",
    "scalability": "Scalability (Concurrency Behaviour)",
    "security": "Security",
    "query_indexing": "Query and Indexing Capabilities",
    "data_model": "Data Model Suitability",
    "cost": "Cost"
}


def map_criteria(profile):
    """
    Map application requirements to the six predefined DBMS
    evaluation criteria.

    Returns suggested criteria, mandatory criteria and reasons.
    """

    workload = profile.get("workload", [])
    data_types = profile.get("data_types", [])
    mandatory_requirements = profile.get(
        "mandatory_requirements", []
    )

    suggested = set()
    mandatory = set()
    reasons = {key: [] for key in CRITERIA}

    # Performance: important for prediction and data retrieval.
    suggested.add("performance")
    reasons["performance"].append(
        "Performance is relevant to neurological prediction "
        "workloads and response time."
    )

    if profile.get("latency_sensitive"):
        reasons["performance"].append(
            "The application requires low response time."
        )

    if any(item in workload for item in [
        "Feature retrieval",
        "Prediction result insertion"
    ]):
        reasons["performance"].append(
            "The selected workload includes feature retrieval "
            "or prediction result insertion."
        )

    # Scalability: based on expected concurrent activity.
    if profile.get("concurrency") is not None:
        suggested.add("scalability")
        reasons["scalability"].append(
            "The application has a specified concurrency requirement."
        )

    # Security: based on selected security needs.
    if profile.get("security"):
        suggested.add("security")
        reasons["security"].append(
            "The application has selected security requirements."
        )

    security_mandatory = {
        "Role-based access control is required",
        "Encryption support is required"
    }

    if security_mandatory.intersection(mandatory_requirements):
        mandatory.add("security")
        reasons["security"].append(
            "Security is mandatory because a non-negotiable "
            "security requirement was selected."
        )

    # Query and indexing: based on retrieval and query workload.
    query_workloads = {
        "Time-range queries",
        "Feature retrieval",
        "Patient history retrieval"
    }

    if query_workloads.intersection(workload):
        suggested.add("query_indexing")
        reasons["query_indexing"].append(
            "The selected workload requires data retrieval, "
            "time-range queries or patient-history queries."
        )

    # Data model suitability: based on the data handled.
    if data_types:
        suggested.add("data_model")
        reasons["data_model"].append(
            "The criterion evaluates how well a DBMS supports "
            "the application's selected data types."
        )

    data_model_mandatory = {
        "Time-series data support is required",
        "Relational transactions are required",
        "Document storage is required"
    }

    if data_model_mandatory.intersection(mandatory_requirements):
        mandatory.add("data_model")
        reasons["data_model"].append(
            "Data Model Suitability is mandatory because a "
            "non-negotiable data storage requirement was selected."
        )

    # Cost: only suggested when a budget preference is provided.
    if profile.get("budget"):
        suggested.add("cost")
        reasons["cost"].append(
            "The application has a specified budget preference."
        )

    # Ensure at least two criteria are suggested.
    # These are general evaluation criteria, not mandatory ones.
    if len(suggested.union(mandatory)) < 2:
        suggested.update({"query_indexing", "data_model"})

        reasons["query_indexing"].append(
            "Included as a general criterion to support "
            "database query evaluation."
        )
        reasons["data_model"].append(
            "Included as a general criterion to evaluate "
            "data storage suitability."
        )

    # Mandatory criteria must also be included in suggestions.
    suggested.update(mandatory)

    result = []

    for criterion_id, criterion_name in CRITERIA.items():
        result.append({
            "criterion_id": criterion_id,
            "criterion_name": criterion_name,
            "suggested": criterion_id in suggested,
            "mandatory": criterion_id in mandatory,
            "reasons": reasons[criterion_id]
        })

    return result
