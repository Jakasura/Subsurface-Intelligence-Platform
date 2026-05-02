import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from io import BytesIO

from utils.render_cards import render_cards
from .generate_reports import generate_anti_collision_report

# ======================================================
# VALIDATION
# ======================================================
def validate_well(df):
    required = {"x", "y", "tvd", "md"}
    return required.issubset(df.columns)


# ======================================================
# FAST VECTOR DISTANCE
# ======================================================
def compute_closest_distance(df1, df2):

    p1 = df1[["x", "y", "tvd"]].values
    p2 = df2[["x", "y", "tvd"]].values

    # Distance matrix
    diff = p1[:, None, :] - p2[None, :, :]
    dist_matrix = np.linalg.norm(diff, axis=2)

    min_idx = np.unravel_index(
        np.argmin(dist_matrix),
        dist_matrix.shape
    )

    i, j = min_idx

    min_dist = dist_matrix[i, j]

    return {
        "distance": float(min_dist),
        "md_a": float(df1.iloc[i]["md"]),
        "md_b": float(df2.iloc[j]["md"]),
        "idx_a": int(i),
        "idx_b": int(j),
        "point_a": p1[i],
        "point_b": p2[j]
    }


# ======================================================
# RISK CLASSIFICATION
# ======================================================
def classify_risk(distance, threshold):

    if distance < threshold * 0.5:
        return "CRITICAL"

    elif distance < threshold:
        return "HIGH"

    elif distance < threshold * 2:
        return "MEDIUM"

    return "LOW"


# ======================================================
# COLOR MAP
# ======================================================
def risk_color(risk):

    return {
        "CRITICAL": "red",
        "HIGH": "orange",
        "MEDIUM": "yellow",
        "LOW": "green"
    }.get(risk, "gray")


# ======================================================
# HEATMAP
# ======================================================
def plot_distance_heatmap(result_df, wells):

    matrix = pd.DataFrame(
        np.nan,
        index=wells,
        columns=wells
    )

    for _, row in result_df.iterrows():

        matrix.loc[row["Well A"], row["Well B"]] = row["Closest Distance"]
        matrix.loc[row["Well B"], row["Well A"]] = row["Closest Distance"]

    np.fill_diagonal(matrix.values, 0)

    fig = go.Figure(
        data=go.Heatmap(
            z=matrix.values,
            x=matrix.columns,
            y=matrix.index
        )
    )

    fig.update_layout(
        title="Inter-Well Distance Heatmap",
        height=650
    )

    return fig


# ======================================================
# LADDER PLOT
# ======================================================
def plot_collision_ladder(result_df, threshold):

    fig = go.Figure()

    for i, row in result_df.iterrows():

        fig.add_trace(
            go.Bar(
                x=[row["Closest Distance"]],
                y=[f"{row['Well A']} vs {row['Well B']}"],
                orientation="h",
                name=row["Risk"]
            )
        )

    fig.add_vline(
        x=threshold,
        line_dash="dash"
    )

    fig.update_layout(
        title="Closest Separation Ladder",
        height=max(450, len(result_df) * 40),
        barmode="group"
    )

    return fig


# ======================================================
# MAIN
# ======================================================
def render_anti_collision_tab(df_trajectory):

    st.header("🚨 Anti-Collision Intelligence")

    if df_trajectory is None or not isinstance(df_trajectory, dict):
        st.info("Upload multiple wells with md, x, y, tvd")
        return

    wells = list(df_trajectory.keys())

    if len(wells) < 2:
        st.warning("Minimum 2 wells required")
        return

    # ==================================================
    # SETTINGS
    # ==================================================
    with st.expander("⚙️ Safety Settings", expanded=True):

        safety_threshold = st.number_input(
            "Collision Safety Threshold",
            min_value=1.0,
            value=50.0,
            step=5.0,
            key="anti_collision_threshold"
        )

    rows = []

    # ==================================================
    # PAIRWISE ANALYSIS
    # ==================================================
    for i in range(len(wells)):

        for j in range(i + 1, len(wells)):

            well_a = wells[i]
            well_b = wells[j]

            df1 = df_trajectory[well_a]
            df2 = df_trajectory[well_b]

            if not validate_well(df1) or not validate_well(df2):
                continue

            result = compute_closest_distance(df1, df2)

            risk = classify_risk(
                result["distance"],
                safety_threshold
            )

            sf = (
                result["distance"] / safety_threshold
                if safety_threshold > 0 else np.nan
            )

            rows.append({
                "Well A": well_a,
                "Well B": well_b,
                "Closest Distance": round(result["distance"], 2),
                "MD A": round(result["md_a"], 2),
                "MD B": round(result["md_b"], 2),
                "Separation Factor": round(sf, 2),
                "Risk": risk
            })

    # ==================================================
    # NO DATA
    # ==================================================
    if not rows:
        st.warning("No valid wells for anti-collision analysis")
        return

    result_df = pd.DataFrame(rows)
    st.session_state["anti_collision_report"] = generate_anti_collision_report(result_df)

    # ==================================================
    # PORTFOLIO METRICS
    # ==================================================
    critical_count = (result_df["Risk"] == "CRITICAL").sum()
    high_count = (result_df["Risk"] == "HIGH").sum()

    render_cards({
        "Well Pairs": len(result_df),
        "Critical": critical_count,
        "High Risk": high_count,
        "Min Separation": round(result_df["Closest Distance"].min(), 2)
    })

    # ==================================================
    # ALERTS
    # ==================================================
    if critical_count > 0:
        st.error("Critical collision risks detected")

    elif high_count > 0:
        st.warning("High collision risks detected")

    else:
        st.success("No major collision risks")

    # ==================================================
    # TABLE
    # ==================================================
    st.subheader("📋 Pairwise Collision Matrix")

    st.dataframe(
        result_df.sort_values("Closest Distance"),
        use_container_width=True
    )

    # ==================================================
    # HEATMAP
    # ==================================================
    st.subheader("🌡 Distance Heatmap")

    st.plotly_chart(
        plot_distance_heatmap(result_df, wells),
        use_container_width=True,
        key="anti_heatmap"
    )

    # ==================================================
    # LADDER
    # ==================================================
    st.subheader("📏 Separation Ladder")

    st.plotly_chart(
        plot_collision_ladder(
            result_df,
            safety_threshold
        ),
        use_container_width=True,
        key="anti_ladder"
    )

    # ==================================================
    # HIGH-RISK FILTER
    # ==================================================
    st.subheader("🚩 Flagged Risks")

    flagged = result_df[
        result_df["Risk"].isin(["CRITICAL", "HIGH"])
    ]

    if len(flagged) > 0:

        st.dataframe(
            flagged.sort_values("Closest Distance"),
            use_container_width=True
        )

    else:
        st.success("No flagged well pairs")

    # ==================================================
    # EXPORT
    # ==================================================
    st.subheader("💾 Export Report")

    csv_data = result_df.to_csv(index=False).encode()

    st.download_button(
        "Download Anti-Collision CSV",
        csv_data,
        "anti_collision_report.csv",
        "text/csv"
    )

    # Excel
    buf = BytesIO()

    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:

        result_df.to_excel(
            writer,
            sheet_name="anti_collision",
            index=False
        )

    st.download_button(
        "Download Anti-Collision Excel",
        buf.getvalue(),
        "anti_collision_report.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )