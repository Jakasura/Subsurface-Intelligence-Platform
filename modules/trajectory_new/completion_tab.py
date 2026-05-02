import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from utils.render_cards import render_cards
from .generate_reports import generate_completion_report

# ======================================================
# ANALYTICS ENGINE
# ======================================================
def analyze_completion(
    df,
    kickoff,
    casing,
    landing,
    toe,
    stage_length=250,
    clusters_per_stage=4
):

    if "md" not in df.columns:
        return None

    max_md = df["md"].max()

    # Clamp toe to survey max
    toe_valid = min(toe, max_md)

    build_length = landing - kickoff
    lateral_length = toe_valid - landing

    stage_count = (
        int(np.ceil(lateral_length / stage_length))
        if lateral_length > 0 else 0
    )

    total_clusters = stage_count * clusters_per_stage

    issues = []

    if not (kickoff < casing < landing < toe):
        issues.append("Invalid section order")

    if toe > max_md:
        issues.append("Toe exceeds surveyed MD")

    if casing > landing:
        issues.append("Casing shoe deeper than landing")

    return {
        "max_md": max_md,
        "toe_valid": toe_valid,
        "build_length": build_length,
        "lateral_length": lateral_length,
        "stage_count": stage_count,
        "total_clusters": total_clusters,
        "issues": issues
    }


# ======================================================
# ARCHITECTURE PLOT
# ======================================================
def plot_completion_architecture(
    kickoff,
    casing,
    landing,
    toe
):

    points = pd.DataFrame({
        "Section": [
            "Kickoff",
            "Casing Shoe",
            "Landing",
            "Toe"
        ],
        "MD": [
            kickoff,
            casing,
            landing,
            toe
        ]
    })

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=points["MD"],
            y=[1] * len(points),
            mode="lines+markers+text",
            text=points["Section"],
            textposition="top center"
        )
    )

    fig.update_layout(
        title="Completion Architecture",
        xaxis_title="Measured Depth",
        yaxis=dict(showticklabels=False),
        height=350
    )

    return fig


# ======================================================
# MAIN
# ======================================================
def render_completion_tab(df_trajectory):

    st.header("🛠 Completion Design Intelligence")

    if "completion_data" not in st.session_state:
        st.session_state["completion_data"] = {}

    if df_trajectory is None:
        st.info("Upload trajectory first")
        return

    # ==================================================
    # WELL SELECT
    # ==================================================
    if isinstance(df_trajectory, dict):
        traj_dict = df_trajectory
        well_names = list(traj_dict.keys())
    else:
        traj_dict = {"Trajectory": df_trajectory}
        well_names = ["Trajectory"]

    selected_well = st.selectbox(
        "Select Well",
        well_names,
        key="completion_well"
    )

    df = traj_dict[selected_well]

    if "md" not in df.columns:
        st.error("Selected trajectory missing MD")
        return

    max_md = float(df["md"].max())

    # ==================================================
    # CONFIG
    # ==================================================
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        kickoff = st.number_input(
            "Kickoff Point",
            value=min(3000.0, max_md),
            key="completion_kickoff"
        )

    with c2:
        casing = st.number_input(
            "Casing Shoe",
            value=min(8500.0, max_md),
            key="completion_casing"
        )

    with c3:
        landing = st.number_input(
            "Landing Point",
            value=min(9000.0, max_md),
            key="completion_landing"
        )

    with c4:
        toe = st.number_input(
            "Toe MD",
            value=min(15000.0, max_md),
            key="completion_toe"
        )

    # ==================================================
    # ADVANCED SETTINGS
    # ==================================================
    with st.expander("⚙️ Completion Parameters", expanded=False):

        c1, c2 = st.columns(2)

        with c1:
            stage_length = st.number_input(
                "Stage Length",
                value=250.0,
                key="completion_stage_length"
            )

        with c2:
            clusters_per_stage = st.number_input(
                "Clusters / Stage",
                value=4,
                key="completion_cluster"
            )

    # ==================================================
    # RUN
    # ==================================================
    result = analyze_completion(
        df,
        kickoff,
        casing,
        landing,
        toe,
        stage_length,
        clusters_per_stage
    )

    if result is None:
        st.error("Unable to analyze completion")
        return

    # ==================================================
    # METRICS
    # ==================================================
    metrics = {
        "Survey Max MD": f"{round(result['max_md'],2)}",
        "Build Length": f"{round(result['build_length'],2)}",
        "Lateral Length": f"{round(result['lateral_length'],2)}",
        "Frac Stages": result["stage_count"],
        "Total Clusters": result["total_clusters"],
        "Toe Validated": f"{round(result['toe_valid'],2)}"
    }

    render_cards(
        metrics,
        cols_per_row=3
    )

    st.session_state["completion_data"][selected_well] = {
        "metrics": metrics,
        "issues": result["issues"],
        "kickoff": kickoff,
        "casing": casing,
        "landing": landing,
        "toe": toe,
        "stage_length": stage_length,
        "clusters_per_stage": clusters_per_stage
    }
    # ==================================================
    # ALERTS
    # ==================================================
    if result["issues"]:

        for issue in result["issues"]:
            st.warning(issue)

    else:
        st.success("Completion architecture validated")

    # ==================================================
    # TABLE
    # ==================================================
    st.subheader("📋 Completion Program")

    rows = [
        {"Section": "Kickoff", "MD": kickoff},
        {"Section": "Casing Shoe", "MD": casing},
        {"Section": "Landing", "MD": landing},
        {"Section": "Toe", "MD": toe},
    ]

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True
    )

    # ==================================================
    # VISUAL
    # ==================================================
    st.subheader("📈 Architecture Plot")

    st.plotly_chart(
        plot_completion_architecture(
            kickoff,
            casing,
            landing,
            toe
        ),
        use_container_width=True,
        key="completion_plot"
    )

    # ==================================================
    # EXPORT
    # ==================================================
    completion_df = pd.DataFrame(rows)

    csv_data = completion_df.to_csv(index=False).encode()

    st.download_button(
        "Download Completion Program CSV",
        csv_data,
        f"{selected_well}_completion_program.csv",
        "text/csv"
    )