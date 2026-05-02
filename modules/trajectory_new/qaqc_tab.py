import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from io import BytesIO

from utils.render_cards import render_cards
from .generate_reports import generate_qaqc_report
from .qaqc_engine import run_qaqc_checks
# ======================================================
# HEALTH SCORE
# ======================================================
def compute_health_score(issues):

    score = 100

    for issue in issues:

        if issue["severity"] == "Critical":
            score -= 25
        elif issue["severity"] == "Warning":
            score -= 10

    return max(score, 0)


# ======================================================
# PLOT
# ======================================================
def plot_md_spacing(df):

    if "md" not in df.columns:
        return None

    md_diff = df["md"].diff()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=md_diff,
            mode="lines+markers",
            name="MD Step"
        )
    )

    fig.update_layout(
        title="MD Interval Consistency",
        xaxis_title="Row",
        yaxis_title="MD Step",
        height=400
    )

    return fig


# ======================================================
# MAIN RENDER
# ======================================================
def render_qaqc_tab(df_trajectory):

    st.header("🧪 QA/QC Validation Dashboard")

    if df_trajectory is None:
        st.info("Upload trajectory data first")
        return

    # ==================================================
    # THRESHOLDS
    # ==================================================
    with st.expander("⚙️ QAQC Threshold Settings", expanded=False):

        c1, c2, c3 = st.columns(3)

        with c1:
            azi_threshold = st.number_input(
                "Azimuth Spike Threshold (°)",
                value=45.0,
                key="qaqc_azi"
            )

        with c2:
            inc_threshold = st.number_input(
                "Inclination Spike Threshold (°)",
                value=10.0,
                key="qaqc_inc"
            )

        with c3:
            gap_multiplier = st.number_input(
                "Gap Multiplier",
                value=3.0,
                key="qaqc_gap"
            )

    # ==================================================
    # TRAJECTORY FORMAT
    # ==================================================
    if isinstance(df_trajectory, dict):
        traj_dict = df_trajectory
    else:
        traj_dict = {"Trajectory": df_trajectory}

    summary_rows = []

    # ==================================================
    # REPORT GENERATION
    # ==================================================
    if isinstance(df_trajectory, dict):
        traj_dict_for_report = df_trajectory
    else:
        traj_dict_for_report = {"Trajectory": df_trajectory}

    qaqc_report = generate_qaqc_report(
        traj_dict_for_report,
        {
            "azi": azi_threshold,
            "inc": inc_threshold,
            "gap": gap_multiplier
        }
    )

    st.session_state["qaqc_report"] = qaqc_report

    # ==================================================
    # LOOP
    # ==================================================
    for i, (well_name, df) in enumerate(traj_dict.items()):

        st.divider()
        st.subheader(f"📍 {well_name}")

        issues, flagged = run_qaqc_checks(
            df,
            azi_threshold,
            inc_threshold,
            gap_multiplier
        )

        score = compute_health_score(issues)

        critical_count = sum(
            1 for x in issues if x["severity"] == "Critical"
        )

        warning_count = sum(
            1 for x in issues if x["severity"] == "Warning"
        )

        # ==================================================
        # CARDS
        # ==================================================
        render_cards({
            "Health Score": f"{score}/100",
            "Critical": critical_count,
            "Warnings": warning_count,
            "Flagged Rows": len(flagged)
        })

        # ==================================================
        # ISSUE DISPLAY
        # ==================================================
        if not issues:
            st.success("No QAQC issues detected")
        else:
            for issue in issues:

                if issue["severity"] == "Critical":
                    st.error(issue["issue"])
                else:
                    st.warning(issue["issue"])

        # ==================================================
        # VISUAL
        # ==================================================
        fig = plot_md_spacing(df)

        if fig:
            st.plotly_chart(
                fig,
                use_container_width=True,
                key=f"qaqc_plot_{i}"
            )

        # ==================================================
        # FLAGGED ROWS
        # ==================================================
        if flagged:

            flagged_df = pd.DataFrame(flagged)

            st.subheader("🚩 Flagged Rows")
            st.dataframe(
                flagged_df,
                use_container_width=True
            )

        summary_rows.append({
            "well": well_name,
            "health_score": score,
            "critical": critical_count,
            "warnings": warning_count,
            "flagged_rows": len(flagged)
        })

    # ==================================================
    # SUMMARY
    # ==================================================
    if summary_rows:

        st.divider()
        st.subheader("📋 QAQC Portfolio Summary")

        summary_df = pd.DataFrame(summary_rows)

        st.dataframe(
            summary_df,
            use_container_width=True
        )

        # ==================================================
        # EXPORT
        # ==================================================
        csv_data = summary_df.to_csv(index=False).encode()

        st.download_button(
            "⬇ Download QAQC Summary CSV",
            csv_data,
            "qaqc_summary.csv",
            "text/csv"
        )