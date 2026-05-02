import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from utils.render_cards import render_cards

from .generate_reports import generate_target_window_report

# ======================================================
# TARGET ANALYSIS ENGINE
# ======================================================
def analyze_target_window(df, top_target, bottom_target):

    required = {"md", "tvd"}

    if not required.issubset(df.columns):
        return None

    df = df.copy()

    # In zone flag
    df["in_zone"] = (
        (df["tvd"] >= top_target) &
        (df["tvd"] <= bottom_target)
    )

    total_points = len(df)

    in_zone_points = df["in_zone"].sum()

    pct_in_zone = (
        (in_zone_points / total_points) * 100
        if total_points > 0 else 0
    )

    # MD exposure
    in_zone_df = df[df["in_zone"]]

    if len(in_zone_df) > 0:

        entry_md = in_zone_df["md"].min()
        exit_md = in_zone_df["md"].max()

        zone_length = exit_md - entry_md

    else:
        entry_md = None
        exit_md = None
        zone_length = 0

    # Target center
    target_center = (top_target + bottom_target) / 2

    avg_deviation = abs(
        df["tvd"] - target_center
    ).mean()

    return {
        "df": df,
        "pct_in_zone": pct_in_zone,
        "entry_md": entry_md,
        "exit_md": exit_md,
        "zone_length": zone_length,
        "avg_deviation": avg_deviation
    }


# ======================================================
# PLOT TARGET CORRIDOR
# ======================================================
def plot_target_window(df, top_target, bottom_target, well_name):

    fig = go.Figure()

    # Trajectory
    fig.add_trace(
        go.Scatter(
            x=df["md"],
            y=df["tvd"],
            mode="lines",
            name=well_name
        )
    )

    # Top target
    fig.add_hline(
        y=top_target,
        line_dash="dash"
    )

    # Bottom target
    fig.add_hline(
        y=bottom_target,
        line_dash="dash"
    )

    fig.update_yaxes(autorange="reversed")

    fig.update_layout(
        title="Target Window Compliance",
        xaxis_title="MD",
        yaxis_title="TVD",
        height=550
    )

    return fig


# ======================================================
# MAIN
# ======================================================
def render_target_window_tab(df_trajectory):

    st.header("🎯 Target Window Intelligence")

    if df_trajectory is None:
        st.info("Upload trajectory first")
        return

    # ==================================================
    # WELL FORMAT
    # ==================================================
    if isinstance(df_trajectory, dict):
        traj_dict = df_trajectory
        well_names = list(traj_dict.keys())
    else:
        traj_dict = {"Trajectory": df_trajectory}
        well_names = ["Trajectory"]

    # ==================================================
    # CONFIG
    # ==================================================
    c1, c2, c3 = st.columns(3)

    with c1:
        top_target = st.number_input(
            "Top TVD",
            value=8000.0,
            key="target_top"
        )

    with c2:
        bottom_target = st.number_input(
            "Bottom TVD",
            value=8500.0,
            key="target_bottom"
        )

    with c3:
        formation_name = st.text_input(
            "Formation",
            "Target Zone",
            key="target_name"
        )

    if top_target >= bottom_target:
        st.error("Top TVD must be shallower than Bottom TVD")
        return

    # ==================================================
    # ANALYSIS
    # ==================================================
    summary_rows = []

    for i, well_name in enumerate(well_names):

        df = traj_dict[well_name]

        result = analyze_target_window(
            df,
            top_target,
            bottom_target
        )

        if result is None:
            st.warning(f"{well_name}: missing md/tvd")
            continue

        st.divider()
        st.subheader(f"📍 {well_name}")

        # Metrics
        metrics = {
            "In-Zone %": f"{round(result['pct_in_zone'], 2)}%",
            "Zone Length": f"{round(result['zone_length'], 2)}",
            "Avg TVD Deviation": f"{round(result['avg_deviation'], 2)}",
            "Entry MD": (
                f"{round(result['entry_md'], 2)}"
                if result["entry_md"] is not None
                else "N/A"
            ),
            "Exit MD": (
                f"{round(result['exit_md'], 2)}"
                if result["exit_md"] is not None
                else "N/A"
            )
        }

        render_cards(metrics, cols_per_row=5)

        # Plot
        st.plotly_chart(
            plot_target_window(
                result["df"],
                top_target,
                bottom_target,
                well_name
            ),
            use_container_width=True,
            key=f"target_plot_{i}"
        )

        summary_rows.append({
            "Well": well_name,
            "Formation": formation_name,
            "In-Zone %": round(result["pct_in_zone"], 2),
            "Zone Length": round(result["zone_length"], 2),
            "Avg Deviation": round(result["avg_deviation"], 2)
        })

    st.session_state["target_window_report"] = generate_target_window_report(summary_rows)
    # ==================================================
    # PORTFOLIO SUMMARY
    # ==================================================
    if summary_rows:

        st.divider()
        st.subheader("📋 Target Compliance Summary")

        summary_df = pd.DataFrame(summary_rows)

        st.dataframe(
            summary_df,
            use_container_width=True
        )

        csv_data = summary_df.to_csv(index=False).encode()

        st.download_button(
            "Download Target Window Report",
            csv_data,
            "target_window_report.csv",
            "text/csv"
        )