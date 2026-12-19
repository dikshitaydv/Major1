
from src.mandatory_filter import evaluate_eligibility

PROFILE = {
    "mandatory_requirements": [
        "Self-hosted deployment must be supported"
    ]
}

DBMS_IDS = [
    "postgresql",
    "mysql",
    "sql_server",
    "mongodb",
    "couchbase",
    "cassandra",
    "influxdb"
]


def make_evidence(dbms_id, status):
    return {
        "dbms_id": dbms_id,
        "requirement_id": "self_hosted",
        "status": status,
        "explanation": "Automated test evidence",
        "evidence_reference": "TEST ONLY"
    }


def get_results(evidence):
    return evaluate_eligibility(PROFILE, evidence)


# TEST 1: All DBMS alternatives pass
results = get_results([
    make_evidence(dbms, "Pass") for dbms in DBMS_IDS
])

assert all(r["status"] == "Eligible" for r in results)
print("TEST 1 PASSED: All Pass")


# TEST 2: All DBMS alternatives are unknown
results = get_results([])

assert all(
    r["status"] == "Retained - Verification Pending"
    for r in results
)
print("TEST 2 PASSED: All Unknown")


# TEST 3: One DBMS fails
results = get_results([
    make_evidence("mongodb", "Fail"),
    make_evidence("postgresql", "Pass")
])

assert sum(r["status"] == "Excluded" for r in results) == 1
assert next(
    r for r in results if r["dbms_id"] == "mongodb"
)["status"] == "Excluded"

print("TEST 3 PASSED: One Fail")


# TEST 4: Multiple DBMS alternatives fail
results = get_results([
    make_evidence("mongodb", "Fail"),
    make_evidence("mysql", "Fail"),
    make_evidence("postgresql", "Pass")
])

assert sum(r["status"] == "Excluded" for r in results) == 2
print("TEST 4 PASSED: Multiple Fail")


# TEST 5: Mixed Pass, Fail and Unknown
results = get_results([
    make_evidence("postgresql", "Pass"),
    make_evidence("mongodb", "Fail")
])

assert next(
    r for r in results if r["dbms_id"] == "postgresql"
)["status"] == "Eligible"

assert next(
    r for r in results if r["dbms_id"] == "mongodb"
)["status"] == "Excluded"

assert all(
    r["status"] == "Retained - Verification Pending"
    for r in results
    if r["dbms_id"] not in ["postgresql", "mongodb"]
)

print("TEST 5 PASSED: Mixed statuses")

print("\nALL MANDATORY FILTER TESTS PASSED!")
