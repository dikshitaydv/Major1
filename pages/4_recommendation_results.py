
import hashlib

import streamlit as st
import pandas as pd

from src.scoring_and_normalization import validate_score_matrix
from src.fuzzy_topsis import calculate_fuzzy_topsis
from src.explainability import generate_recommendation_explanations
from src.sensitivity import run_sensitivity_analysis


st.set_page_config(
    page_title="Fuzzy TOPSIS - DBMS Recommendation",
    layout="wide"
)

st.title("Fuzzy TOPSIS - DBMS Recommendation")

st.write(
    "Upload the verified DBMS score matrix to calculate "
    "the final ranking using Fuzzy AHP weights."
)

# --------------------------------------------------
# 1. CHECK PREVIOUS STAGES
# --------------------------------------------------

selected_criteria = st.session_state.get("selected_criteria", [])
ahp_result = st.session_state.get("ahp_result")
eligibility_results = st.session_state.get("eligibility_results")

if not selected_criteria:
    st.warning("Please complete Criteria Mapping and Selection first.")
    st.stop()

if not ahp_result:
    st.warning("Please calculate Fuzzy AHP weights first.")
    st.stop()

if ahp_result.get("consistency_status") != "Acceptable":
    st.error(
        "Fuzzy AHP consistency is not acceptable. "
        "Please revise your pairwise comparisons in Page 3."
    )
    st.stop()

if eligibility_results is None:
    st.warning(
        "Please complete DBMS Eligibility and Criteria Selection first."
    )
    st.stop()


# --------------------------------------------------
# 2. APPLY MANDATORY ELIGIBILITY FILTER
# --------------------------------------------------

excluded_ids = {
    item["dbms_id"]
    for item in eligibility_results
    if item["status"] == "Excluded"
}

retained_ids = {
    item["dbms_id"]
    for item in eligibility_results
    if item["status"] != "Excluded"
}

pending_ids = {
    item["dbms_id"]
    for item in eligibility_results
    if item["status"] == "Retained - Verification Pending"
}

eligibility_signature = hashlib.sha256(
    "|".join(
        sorted(
            f"{item['dbms_id']}:{item['status']}"
            for item in eligibility_results
        )
    ).encode("utf-8")
).hexdigest()

previous_eligibility_signature = st.session_state.get(
    "eligibility_signature"
)

if eligibility_signature != previous_eligibility_signature:

    st.session_state["eligibility_signature"] = eligibility_signature

    st.session_state.pop("topsis_result", None)
    st.session_state.pop("explanation_result", None)
    st.session_state.pop("sensitivity_result", None)

st.header("DBMS Eligibility Summary")

eligibility_summary = pd.DataFrame([
    {
        "DBMS": item["dbms_name"],
        "Eligibility Status": item["status"],
        "Reason": item["reason"]
    }
    for item in eligibility_results
])

st.dataframe(
    eligibility_summary,
    use_container_width=True,
    hide_index=True
)

col1, col2, col3 = st.columns(3)

col1.metric("Retained DBMSs", len(retained_ids))
col2.metric("Excluded DBMSs", len(excluded_ids))
col3.metric("Pending Verification", len(pending_ids))

if excluded_ids:
    st.warning(
        "Excluded DBMS alternatives will not participate in Fuzzy TOPSIS: "
        + ", ".join(sorted(excluded_ids))
    )

if pending_ids:
    st.info(
        "The following DBMS alternatives are retained because no verified "
        "failure was found, but some mandatory requirements remain unknown: "
        + ", ".join(sorted(pending_ids))
    )

if not retained_ids:
    st.error(
        "No DBMS alternatives remain eligible for recommendation. "
        "Please review the mandatory requirements and eligibility evidence."
    )
    st.stop()


# --------------------------------------------------
# 3. DISPLAY SELECTED CRITERIA AND WEIGHTS
# --------------------------------------------------

st.divider()
st.header("Selected Criteria and Weights")

weights_df = pd.DataFrame([
    {
        "Criterion": item["criterion_name"],
        "Weight": round(item["weight"], 4)
    }
    for item in ahp_result["weights"]
])

st.dataframe(
    weights_df,
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# 4. UPLOAD SCORE MATRIX
# --------------------------------------------------

st.divider()
st.header("Upload DBMS Score Matrix")

st.write(
    "Upload the complete score matrix prepared from verified "
    "DBMS evidence and the scoring workbook."
)

st.caption(
    "Required columns: dbms_id, criterion_id, "
    "score_1_to_5, evidence_url, justification."
)

st.caption(
    "The uploaded matrix should contain all six DBMS alternatives "
    "and the six evaluation criteria. Eligibility filtering is "
    "applied after validation."
)

DEFAULT_SCORE_MATRIX = (
    "data/benchmark_results/dbms_score_matrix_verified.csv"
)

use_default_matrix = st.checkbox(
    "Use the project's verified DBMS score matrix",
    value=True
)

uploaded_file = st.file_uploader(
    "Upload a different DBMS Score Matrix (optional)",
    type=["csv"],
    key="dbms_score_upload"
)

if use_default_matrix or uploaded_file is None:
    score_df = pd.read_csv(DEFAULT_SCORE_MATRIX)
    file_signature = hashlib.sha256(
        score_df.to_csv(index=False).encode("utf-8")
    ).hexdigest()
else:
    file_bytes = uploaded_file.getvalue()
    file_signature = hashlib.sha256(file_bytes).hexdigest()
    score_df = pd.read_csv(uploaded_file)


# --------------------------------------------------
# 5. VALIDATE AND FILTER SCORE MATRIX
# --------------------------------------------------

if use_default_matrix or uploaded_file is not None:

    try:

        previous_signature = st.session_state.get(
            "score_file_signature"
        )

        if file_signature != previous_signature:

            st.session_state["score_file_signature"] = file_signature

            st.session_state.pop("validated_score_matrix", None)
            st.session_state.pop("score_matrix_valid", None)
            st.session_state.pop("topsis_result", None)
            st.session_state.pop("explanation_result", None)
            st.session_state.pop("sensitivity_result", None)

        st.subheader("Uploaded File Preview")

        st.dataframe(
            score_df,
            use_container_width=True,
            hide_index=True
        )

        validation = validate_score_matrix(
            score_df,
            selected_criteria
        )

        st.divider()
        st.subheader("Score Matrix Validation")

        if not validation["valid"]:

            st.session_state["score_matrix_valid"] = False

            st.session_state.pop("validated_score_matrix", None)
            st.session_state.pop("topsis_result", None)
            st.session_state.pop("explanation_result", None)
            st.session_state.pop("sensitivity_result", None)

            st.error(
                "The uploaded score matrix contains validation errors."
            )

            for error in validation["errors"]:
                st.write(f"- {error}")

        else:

            st.success("Score matrix validation successful!")

            validated_df = validation["data"]

            st.session_state["validated_score_matrix"] = validated_df
            st.session_state["score_matrix_valid"] = True

            st.write(
                f"**DBMS alternatives in uploaded matrix:** "
                f"{validated_df['dbms_id'].nunique()}"
            )

            st.write(
                f"**Criteria evaluated:** "
                f"{validated_df['criterion_id'].nunique()}"
            )

            # --------------------------------------------------
            # 6. APPLY ELIGIBILITY TO VALIDATED MATRIX
            # --------------------------------------------------

            eligible_df = validated_df[
                validated_df["dbms_id"].isin(retained_ids)
            ].copy()

            excluded_df = validated_df[
                validated_df["dbms_id"].isin(excluded_ids)
            ].copy()

            st.divider()
            st.header("Eligibility-Based Score Matrix")

            st.write(
                f"**Alternatives retained for ranking:** "
                f"{eligible_df['dbms_id'].nunique()}"
            )

            st.write(
                f"**Alternatives excluded from ranking:** "
                f"{excluded_df['dbms_id'].nunique()}"
            )

            if not excluded_df.empty:

                with st.expander("View excluded DBMS alternatives"):

                    st.dataframe(
                        excluded_df,
                        use_container_width=True,
                        hide_index=True
                    )

            if eligible_df.empty:

                st.error(
                    "No DBMS alternatives are available for ranking "
                    "after mandatory filtering."
                )
                st.stop()

            # --------------------------------------------------
            # 7. FUZZY TOPSIS
            # --------------------------------------------------

            st.divider()
            st.header("Final DBMS Recommendation")

            criterion_directions = {
                item["criterion_id"]: "benefit"
                for item in selected_criteria
            }

            if st.button(
                "Calculate Final DBMS Ranking",
                type="primary"
            ):

                try:

                    result = calculate_fuzzy_topsis(
                        eligible_df,
                        ahp_result["weights"],
                        criterion_directions
                    )

                    st.session_state["topsis_result"] = result

                    st.session_state.pop(
                        "explanation_result", None
                    )

                    st.session_state.pop(
                        "sensitivity_result", None
                    )

                    st.success(
                        "Fuzzy TOPSIS ranking calculated successfully!"
                    )

                except (ValueError, KeyError) as error:

                    st.error(
                        f"TOPSIS calculation failed: {error}"
                    )

            # --------------------------------------------------
            # 8. DISPLAY RANKING
            # --------------------------------------------------

            result = st.session_state.get("topsis_result")

            if result is not None:

                ranking_df = result["ranking"]

                if not isinstance(ranking_df, pd.DataFrame):
                    ranking_df = pd.DataFrame(ranking_df)

                ranking_df = ranking_df.sort_values(
                    "rank"
                ).reset_index(drop=True)

                st.subheader("DBMS Ranking")

                display_ranking = ranking_df[
                    [
                        "rank",
                        "dbms_id",
                        "closeness_coefficient",
                        "distance_positive",
                        "distance_negative"
                    ]
                ].rename(
                    columns={
                        "rank": "Rank",
                        "dbms_id": "DBMS",
                        "closeness_coefficient": "Closeness Coefficient",
                        "distance_positive": "Distance from Positive Ideal",
                        "distance_negative": "Distance from Negative Ideal"
                    }
                ).round(4)

                st.dataframe(
                    display_ranking,
                    use_container_width=True,
                    hide_index=True
                )

                # --------------------------------------------------
                # 9. TOP RECOMMENDATION
                # --------------------------------------------------

                best_dbms = ranking_df.iloc[0]

                st.subheader("Recommended DBMS")

                st.success(
                    f"Top-ranked DBMS: {best_dbms['dbms_id']}"
                )

                st.metric(
                    "Closeness Coefficient",
                    round(
                        float(best_dbms["closeness_coefficient"]),
                        4
                    )
                )

                st.caption(
                    "The top-ranked DBMS has the highest relative "
                    "closeness to the fuzzy positive ideal solution "
                    "among the retained alternatives."
                )

                # --------------------------------------------------
                # 10. RECOMMENDATION EXPLANATIONS
                # --------------------------------------------------

                st.divider()
                st.header("Recommendation Explanations")

                try:

                    explanation_df = generate_recommendation_explanations(
                        eligible_df,
                        ahp_result["weights"],
                        ranking_df
                    )

                    st.session_state["explanation_result"] = explanation_df

                    for _, explanation in explanation_df.iterrows():

                        with st.expander(
                            f"Rank {explanation['rank']}: "
                            f"{explanation['dbms_id']}"
                        ):

                            st.write(explanation["explanation"])

                            st.write("**Strengths**")

                            for item in explanation["strengths"]:
                                st.write(f"- {item}")

                            st.write("**Weaknesses**")

                            for item in explanation["weaknesses"]:
                                st.write(f"- {item}")

                            st.write("**Neutral criteria**")

                            for item in explanation["neutral"]:
                                st.write(f"- {item}")

                except (ValueError, KeyError) as error:

                    st.error(
                        f"Unable to generate explanations: {error}"
                    )

                # --------------------------------------------------
                # 11. SENSITIVITY ANALYSIS
                # --------------------------------------------------

                st.divider()
                st.header("Sensitivity Analysis")

                st.write(
                    "This analysis checks whether the DBMS ranking "
                    "changes when criterion weights are adjusted."
                )

                if st.button("Run Sensitivity Analysis"):

                    try:

                        sensitivity = run_sensitivity_analysis(
                            eligible_df,
                            ahp_result["weights"],
                            criterion_directions
                        )

                        st.session_state["sensitivity_result"] = sensitivity

                        st.success(
                            "Sensitivity analysis completed successfully!"
                        )

                    except (ValueError, KeyError) as error:

                        st.error(
                            f"Sensitivity analysis failed: {error}"
                        )

                sensitivity = st.session_state.get(
                    "sensitivity_result"
                )

                if sensitivity is not None:

                    st.subheader("Sensitivity Analysis Results")

                    st.write(
                        f"**Original top-ranked DBMS:** "
                        f"{sensitivity['base_top_dbms']}"
                    )

                    st.dataframe(
                        sensitivity["scenario_results"].round(4),
                        use_container_width=True,
                        hide_index=True
                    )

                    retained = int(
                        sensitivity["scenario_results"][
                            "top_rank_retained"
                        ].sum()
                    )

                    total = len(
                        sensitivity["scenario_results"]
                    )

                    st.write(
                        f"The original top-ranked DBMS remained first "
                        f"in {retained} out of {total} tested scenarios."
                    )

                    with st.expander("View detailed scenario rankings"):

                        for scenario in sensitivity["detailed_results"]:

                            st.write(f"**{scenario['scenario']}**")

                            detail_df = scenario["ranking"].copy()

                            st.dataframe(
                                detail_df.round(4),
                                use_container_width=True,
                                hide_index=True
                            )

                # --------------------------------------------------
                # 12. DOWNLOAD RANKING
                # --------------------------------------------------

                st.divider()

                csv_data = display_ranking.to_csv(index=False)

                st.download_button(
                    "Download DBMS Ranking (CSV)",
                    data=csv_data,
                    file_name="dbms_recommendation_ranking.csv",
                    mime="text/csv"
                )

                st.caption(
                    "Method: Fuzzy TOPSIS with triangular fuzzy "
                    "ratings and Fuzzy AHP criteria weights. "
                    "Only alternatives retained by mandatory filtering "
                    "are included in the ranking."
                )

    except Exception as error:

        st.error(
            f"Unable to process uploaded file: {error}"
        )

else:

    st.info(
        "Upload the DBMS score matrix to continue."
    )
