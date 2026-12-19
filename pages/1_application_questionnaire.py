
import streamlit as st
from src.profile_builder import build_application_profile

st.set_page_config(
    page_title="Application Questionnaire",
    layout="wide"
)

st.title("Application Requirements Questionnaire")

st.write(
    "Enter the requirements of your neurological prediction "
    "application. These answers will be used to identify suitable DBMS alternatives."
)

with st.form("application_questionnaire"):

    st.header("1. Application Information")

    application_type = st.selectbox(
        "Select your application type",
        [
            "EEG-based Seizure Detection",
            "Parkinson's Voice-based Prediction",
            "Clinical Data-based Prediction",
            "Other Neurological Prediction Application"
        ]
    )

    st.header("2. Data Characteristics")

    data_types = st.multiselect(
        "What types of data will your application handle?",
        [
            "Structured relational data",
            "Time-series / sensor data",
            "Unstructured data",
            "Semi-structured data"
        ]
    )

    data_volume = st.selectbox(
        "Expected data volume",
        [
            "Not specified",
            "Small (less than 1 GB)",
            "Medium (1–100 GB)",
            "Large (100 GB–1 TB)",
            "Very large (above 1 TB)"
        ]
    )

    estimated_records = st.text_input(
        "Estimated number of records (optional)",
        placeholder="Example: 100000"
    )

    st.header("3. Workload Requirements")

    workload = st.multiselect(
        "What operations will be performed frequently?",
        [
            "Read-heavy",
            "Write-heavy",
            "Balanced read and write",
            "Time-range queries",
            "Feature retrieval",
            "Prediction result insertion",
            "Patient history retrieval"
        ]
    )

    st.header("4. Performance Expectations")

    latency_requirement = st.selectbox(
        "How important is response time?",
        [
            "Not specified",
            "Very low (real-time)",
            "Low",
            "Moderate",
            "High latency is acceptable"
        ]
    )

    st.header("5. Concurrency Requirements")

    concurrent_users = st.number_input(
        "Expected number of concurrent users/workers",
        min_value=0,
        value=0,
        step=1,
        help="Enter 0 if this information is not known."
    )

    st.header("6. Security Requirements")

    security_requirements = st.multiselect(
        "Select required security capabilities",
        [
            "Authentication",
            "Role-based access control",
            "Encryption",
            "Audit logging",
            "Data access restrictions"
        ]
    )

    st.header("7. Deployment Requirements")

    deployment = st.selectbox(
        "Preferred deployment method",
        [
            "Not specified",
            "Self-hosted / On-premises",
            "Cloud-based",
            "Hybrid deployment"
        ]
    )

    st.header("8. Budget Requirements")

    budget = st.selectbox(
        "What is your budget preference?",
        [
            "Not specified",
            "Free / Open-source preferred",
            "Low budget",
            "Moderate budget",
            "Paid enterprise solutions acceptable"
        ]
    )

    st.header("9. Mandatory Requirements")

    st.caption(
        "Select only requirements that your application cannot "
        "operate without. These will be checked separately."
    )

    mandatory_requirements = st.multiselect(
        "Select non-negotiable requirements",
        [
            "Self-hosted deployment must be supported",
            "Time-series data support is required",
            "Relational transactions are required",
            "Document storage is required",
            "Role-based access control is required",
            "Encryption support is required"
        ]
    )

    st.header("10. Additional Information")

    additional_notes = st.text_area(
        "Any other application requirements? (optional)"
    )

    submitted = st.form_submit_button(
        "Submit Application Requirements",
        type="primary"
    )


if submitted:

    if not data_types:
        st.error("Please select at least one data type.")

    elif not workload:
        st.error("Please select at least one workload operation.")

    elif estimated_records.strip() and not estimated_records.strip().isdigit():
        st.error("Enter a valid whole number for estimated records.")

    else:
        record_count = (
            int(estimated_records.strip())
            if estimated_records.strip()
            else None
        )

        answers = {
            "application_type": application_type,
            "data_types": data_types,
            "data_volume": (
                None if data_volume == "Not specified"
                else data_volume
            ),
            "estimated_records": record_count,
            "workload": workload,
            "latency_requirement": (
                None if latency_requirement == "Not specified"
                else latency_requirement
            ),
            "concurrent_users": (
                int(concurrent_users)
                if concurrent_users > 0 else None
            ),
            "security_requirements": security_requirements,
            "deployment": (
                None if deployment == "Not specified"
                else deployment
            ),
            "budget": (
                None if budget == "Not specified"
                else budget
            ),
            "mandatory_requirements": mandatory_requirements,
            "additional_notes": additional_notes.strip()
        }

        profile = build_application_profile(answers)

        st.session_state["application_answers"] = answers
        st.session_state["application_profile"] = profile

        st.success("Application profile generated successfully!")

        st.subheader("Application Profile Summary")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Application type:**", profile["application_type"])
            st.write("**Dominant data model:**", profile["dominant_data_model"])
            st.write("**Workload:**", profile["workload_type"])

        with col2:
            st.write("**Latency sensitive:**", profile["latency_sensitive"])
            st.write("**Concurrency:**", profile["concurrency_category"])
            st.write("**Data volume:**", profile["data_volume"] or "Unknown")

        st.subheader("Complete Structured Profile")

        st.json(profile)

        st.download_button(
            "Download Application Profile (JSON)",
            data=__import__("json").dumps(profile, indent=4),
            file_name="application_profile.json",
            mime="application/json"
        )

        st.info(
            "Your application profile is saved in this Streamlit "
            "session and can be used by the next stage."
        )
