
import streamlit as st
import pandas as pd

from src.mandatory_filter import evaluate_eligibility
from src.criteria_mapper import map_criteria

st.set_page_config(
    page_title="DBMS Eligibility and Criteria",
    layout="wide"
)

st.title("DBMS Eligibility and Criteria Selection")

profile = st.session_state.get("application_profile")

if not profile:
    st.warning("Please complete the Application Questionnaire first.")
    st.stop()

# --------------------------------------------------
# PART 1: MANDATORY DBMS FILTERING
# --------------------------------------------------

st.header("1. DBMS Eligibility and Mandatory Filtering")

st.write("**Application:**", profile["application_type"])

mandatory_requirements = profile.get("mandatory_requirements", [])

if not mandatory_requirements:
    st.info("No mandatory requirements were selected.")
else:
    st.write("**Selected mandatory requirements:**")
    for requirement in mandatory_requirements:
        st.write(f"- {requirement}")

evidence_records = st.session_state.get(
    "dbms_capability_evidence", []
)

results = evaluate_eligibility(profile, evidence_records)
st.session_state["eligibility_results"] = results


summary_data = []

for result in results:
    summary_data.append({
        "DBMS": result["dbms_name"],
        "Eligibility Status": result["status"],
        "Explanation": result["reason"]
    })

st.dataframe(
    pd.DataFrame(summary_data),
    use_container_width=True,
    hide_index=True
)

eligible_count = sum(
    1 for result in results
    if result["status"] != "Excluded"
)

excluded_count = sum(
    1 for result in results
    if result["status"] == "Excluded"
)

col1, col2 = st.columns(2)
col1.metric("Retained DBMS alternatives", eligible_count)
col2.metric("Excluded DBMS alternatives", excluded_count)

with st.expander("View detailed eligibility checks"):
    for result in results:
        st.subheader(result["dbms_name"])
        st.write("**Status:**", result["status"])
        st.write("**Decision:**", result["reason"])

        if result["checks"]:
            check_data = []

            for check in result["checks"]:
                check_data.append({
                    "Requirement": check["requirement"],
                    "Status": check["status"],
                    "Explanation": check["explanation"],
                    "Evidence": check["evidence_reference"] or "Not available"
                })

            st.dataframe(
                pd.DataFrame(check_data),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.write("No mandatory checks selected.")

st.caption(
    "A DBMS is excluded only when at least one mandatory "
    "requirement has a verified Fail. Unknown evidence does not "
    "result in exclusion."
)

# --------------------------------------------------
# PART 2: CRITERIA MAPPING AND SELECTION
# --------------------------------------------------

st.divider()
st.header("2. Criteria Mapping and Selection")

st.write(
    "The system maps the application's requirements to six "
    "predefined evaluation criteria. You can review the suggested "
    "criteria before proceeding to Fuzzy AHP."
)

mapped_criteria = map_criteria(profile)

selected_criteria = []

for item in mapped_criteria:

    criterion_id = item["criterion_id"]
    criterion_name = item["criterion_name"]

    default_value = (
        item["suggested"] or item["mandatory"]
    )

    if item["mandatory"]:
        st.checkbox(
            criterion_name,
            value=True,
            key=f"criterion_{criterion_id}",
            disabled=True
        )
        selected = True

    else:
        selected = st.checkbox(
            criterion_name,
            value=default_value,
            key=f"criterion_{criterion_id}"
        )

    if selected:
        selected_criteria.append({
            "criterion_id": criterion_id,
            "criterion_name": criterion_name,
            "mandatory": item["mandatory"],
            "reasons": item["reasons"]
        })

    with st.expander(f"Why is {criterion_name} included?"):
        if item["reasons"]:
            for reason in item["reasons"]:
                st.write(f"- {reason}")
        else:
            st.write(
                "This criterion is available for selection "
                "but was not automatically suggested."
            )

st.divider()

st.subheader("Selection Summary")

st.write(
    f"**Selected criteria:** {len(selected_criteria)} out of 6"
)

if len(selected_criteria) < 2:
    st.error(
        "Please select at least two criteria to continue "
        "to pairwise comparison."
    )

else:
    st.success(
        "Criteria selection is valid. You can proceed to Fuzzy AHP."
    )

if st.button("Save Criteria Selection", type="primary"):

    if len(selected_criteria) < 2:
        st.error("At least two criteria must be selected.")

    else:
        st.session_state["mapped_criteria"] = mapped_criteria
        st.session_state["selected_criteria"] = selected_criteria

        st.success("Criteria selection saved successfully!")

        st.write("**Your selected criteria:**")

        for criterion in selected_criteria:
            st.write(
                f"- {criterion['criterion_name']}"
                + (" (Mandatory)" if criterion["mandatory"] else "")
            )
