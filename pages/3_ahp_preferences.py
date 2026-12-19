
import streamlit as st
import pandas as pd
from itertools import combinations

from src.fuzzy_ahp import calculate_fuzzy_ahp, FUZZY_SCALE

st.set_page_config(
    page_title="Fuzzy AHP Preferences",
    layout="wide"
)

st.title("Fuzzy AHP - Criteria Importance")

st.write(
    "Compare the selected criteria in pairs. For each pair, "
    "choose which criterion is more important and indicate the "
    "strength of that preference."
)

selected_criteria = st.session_state.get("selected_criteria", [])

if len(selected_criteria) < 2:
    st.warning(
        "Please select and save at least two criteria on "
        "the Eligibility and Criteria Selection page first."
    )
    st.stop()

st.subheader("Selected Criteria")

for criterion in selected_criteria:
    st.write(f"- {criterion['criterion_name']}")

pairs = list(combinations(selected_criteria, 2))

st.info(
    f"You have {len(selected_criteria)} criteria, so "
    f"{len(pairs)} pairwise comparisons are required."
)

judgement_options = [
    "Equal importance",
    "First criterion is Slightly more important",
    "First criterion is Moderately more important",
    "First criterion is Strongly more important",
    "First criterion is Very strongly more important",
    "First criterion is Extremely more important",
    "Second criterion is Slightly more important",
    "Second criterion is Moderately more important",
    "Second criterion is Strongly more important",
    "Second criterion is Very strongly more important",
    "Second criterion is Extremely more important"
]

with st.form("fuzzy_ahp_form"):

    st.subheader("Pairwise Comparisons")

    comparisons = []

    for index, (criterion_a, criterion_b) in enumerate(pairs):

        st.markdown(
            f"**Comparison {index + 1}:** "
            f"{criterion_a['criterion_name']} vs "
            f"{criterion_b['criterion_name']}"
        )

        judgement = st.selectbox(
            "Select the relative importance",
            judgement_options,
            key=f"ahp_comparison_{index}"
        )

        comparisons.append({
            "criterion_a": criterion_a["criterion_id"],
            "criterion_b": criterion_b["criterion_id"],
            "judgement": judgement
        })

        st.divider()

    submitted = st.form_submit_button(
        "Calculate Fuzzy AHP Weights",
        type="primary"
    )


if submitted:

    try:
        result = calculate_fuzzy_ahp(
            selected_criteria,
            comparisons
        )

        st.session_state["ahp_comparisons"] = comparisons
        st.session_state["ahp_result"] = result

        st.success("Fuzzy AHP weights calculated successfully!")

        st.subheader("Final Criteria Weights")

        weights_df = pd.DataFrame([
            {
                "Criterion": item["criterion_name"],
                "Fuzzy Weight (l, m, u)": str(
                    tuple(round(x, 4) for x in item["fuzzy_weight"])
                ),
                "Normalized Weight": round(item["weight"], 4)
            }
            for item in result["weights"]
        ])

        st.dataframe(
            weights_df,
            use_container_width=True,
            hide_index=True
        )

        st.write(
            "**Weight total:**",
            round(
                sum(item["weight"] for item in result["weights"]),
                6
            )
        )

        st.subheader("Consistency Check")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Lambda Max",
            round(result["lambda_max"], 4)
        )

        col2.metric(
            "Consistency Index",
            round(result["consistency_index"], 4)
        )

        col3.metric(
            "Consistency Ratio",
            round(result["consistency_ratio"], 4)
        )

        if result["consistency_status"] == "Acceptable":
            st.success(
                "Consistency is acceptable (CR ≤ 0.10)."
            )
        else:
            st.warning(
                "The comparisons may be inconsistent. "
                "Please review your pairwise answers. "
                "The calculated weights are shown for review, "
                "but should not be treated as validated."
            )

        st.subheader("Fuzzy Pairwise Comparison Matrix")

        criterion_names = [
            item["criterion_name"]
            for item in selected_criteria
        ]

        fuzzy_matrix = result["fuzzy_matrix"]

        matrix_data = []

        for i, name in enumerate(criterion_names):
            row = {"Criterion": name}

            for j, column_name in enumerate(criterion_names):
                values = fuzzy_matrix[i][j]

                row[column_name] = str(
                    tuple(round(x, 3) for x in values)
                )

            matrix_data.append(row)

        st.dataframe(
            pd.DataFrame(matrix_data),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Method: Buckley Fuzzy AHP using triangular fuzzy "
            "numbers, fuzzy geometric means, centroid "
            "defuzzification and normalized weights."
        )

        st.caption(
            "Consistency Ratio is calculated from the modal "
            "values of the fuzzy comparisons using the standard "
            "AHP random index."
        )

    except (ValueError, KeyError, ZeroDivisionError) as error:
        st.error(f"Unable to calculate Fuzzy AHP: {error}")
