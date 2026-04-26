import streamlit as st
from modules.reservoir.visualization.tornado_plots import plot_tornado
from modules.reservoir.core.uncertainty import compute_percentiles
from utils.render_cards import render_cards
from modules.reservoir.visualization.montecarlo_plots import plot_histogram, plot_overlay_histogram

from modules.reservoir.visualization.montecarlo_plots import (
    plot_recoverable_box,
    plot_inplace_distribution,
    plot_qi_distribution
)


def register_fig(key, fig, tags=None):
    if "fig_registry" not in st.session_state:
        st.session_state["fig_registry"] = {}

    st.session_state["fig_registry"][key] = {
        "figure": fig,
        "tags": tags or []
    }


def render_visualization_ui(df):
    st.subheader("📊 Visualization")

    df_raw = st.session_state.get("mc_df")

    if df_raw is None:
        st.warning("Run Monte Carlo first")
        return

    # =====================================================
    # METRIC SWITCH (FIRST - SOURCE OF TRUTH)
    # =====================================================
    metric = st.radio(
        "Select Metric",
        ["OIIP", "GIIP", "QI"],
        horizontal=True,
        key="metric_radio"
    )

    allowed_fluid = {
        "OIIP": ["oil", "gas_oil"],
        "GIIP": ["gas", "gas_oil"],
        "QI": ["oil", "gas", "gas_oil"]
    }[metric]

    df_filtered = df_raw[df_raw["fluid_system"].isin(allowed_fluid)]

    # =========================
    # RESET STATE ON CHANGE
    # =========================
    if "last_metric" not in st.session_state:
        st.session_state["last_metric"] = metric

    if metric != st.session_state["last_metric"]:
        st.session_state["shared_sc"] = None
        st.session_state["compare_scenarios_selector"] = []
        st.session_state["last_metric"] = metric

    # =====================================================
    # FILTER DATA (ONLY FOR VISUALIZATION, NOT UI)
    # =====================================================
    if df_filtered is None or len(df_filtered) == 0:
        st.warning("No data for selected metric")
        return

    if "fluid_system" not in df_filtered.columns:
        st.error("fluid_system column missing. Re-run Monte Carlo.")
        return
    # =====================================================
    # QI MODE
    # =====================================================
    qi_mode = None
    if metric == "QI":
        qi_mode = st.radio(
            "QI Type",
            ["QI Oil", "QI Gas", "QI Total"],
            horizontal=True,
            key="qi_mode"
        )

    qi_map = {
        "QI Oil": "qi_oil",
        "QI Gas": "qi_gas",
        "QI Total": "qi_total"
    }

    metric_map = {
        "OIIP": "oiip",
        "GIIP": "giip",
    }

    if metric == "QI":

        if qi_mode == "QI Oil":
            df_filtered = df_filtered[df_filtered["fluid_system"].isin(["oil", "gas_oil"])]

        elif qi_mode == "QI Gas":
            df_filtered = df_filtered[df_filtered["fluid_system"].isin(["gas", "gas_oil"])]

        elif qi_mode == "QI Total":
            df_filtered = df_filtered[df_filtered["fluid_system"] == "gas_oil"]

    column = qi_map[qi_mode] if metric == "QI" else metric_map[metric]

    if column not in df_filtered.columns:
        st.error(f"Column '{column}' not found in results")
        return

    df_filtered = df_filtered.dropna(subset=[column])

    st.caption(f"Active fluid systems (filtered): {df_filtered['fluid_system'].unique()}")

    # =====================================================
    # IMPORTANT FIX: UI MUST USE RAW SCENARIOS
    # =====================================================
    scenarios = df_filtered["scenario"].unique()

    viz_mode = st.radio(
        "View Mode",
        ["Single Scenario", "Compare Scenarios"],
        horizontal=True,
        key="viz_mode"
    )

    # =====================================================
    # SINGLE SCENARIO
    # =====================================================
    if viz_mode == "Single Scenario":

        sc_name = st.selectbox(
            "Scenario",
            scenarios,
            key=f"shared_sc_{metric}"
        )

        df_sc = df_filtered[df_filtered["scenario"] == sc_name]

        percentiles = compute_percentiles(df_sc[column])

        st.subheader(f"📊 {metric} Key Metrics")

        c1, c2, c3 = st.columns(3)

        with c1:
            render_cards({"P10": f"{percentiles['P10']:,.0f}"})
        with c2:
            render_cards({"P50": f"{percentiles['P50']:,.0f}"})
        with c3:
            render_cards({"P90": f"{percentiles['P90']:,.0f}"})

        st.divider()

        fig_hist = plot_histogram(df_sc, percentiles, sc_name, column=column)
        st.plotly_chart(fig_hist, use_container_width=True)

        register_fig(
            key=f"mc_hist_{sc_name}_{metric}",
            fig=fig_hist,
            tags=["mc", "hist", metric, sc_name]
        )

    # =====================================================
    # COMPARE MODE
    # =====================================================
    else:

        compare = st.multiselect(
            "Compare Scenarios",
            scenarios,
            default=list(scenarios),
            key=f"compare_{metric}"
        )

        if not compare:
            st.warning("Select at least one scenario")
            return

        st.subheader("📊 Key Metrics & Histogram")

        for sc in compare:

            df_sc = df_filtered[df_filtered["scenario"] == sc]
            p = compute_percentiles(df_sc[column])

            st.markdown(f"### 🧪 {sc}")

            c1, c2, c3 = st.columns(3)

            with c1:
                render_cards({"P10": f"{p['P10']:,.0f}"})
            with c2:
                render_cards({"P50": f"{p['P50']:,.0f}"})
            with c3:
                render_cards({"P90": f"{p['P90']:,.0f}"})

        st.divider()

        df_cmp = df_filtered[df_filtered["scenario"].isin(compare)]

        fig_overlay = plot_overlay_histogram(df_cmp, column=column)
        st.plotly_chart(fig_overlay, use_container_width=True)

        register_fig(
            key=f"mc_overlay_{metric}_{'_'.join(compare)}",
            fig=fig_overlay,
            tags=["mc", "overlay", metric] + compare
        )

    st.divider()

    # =====================================================
    # SENSITIVITY
    # =====================================================
    st.subheader("📊 Sensitivity Analysis")

    if viz_mode == "Single Scenario":

        fig_tornado = plot_tornado(df_sc, sc_name, column=column)
        st.plotly_chart(fig_tornado, use_container_width=False)
        st.session_state[f"fig_tornado_{sc_name}"] = fig_tornado

    else:

        for sc in compare:

            df_sc = df_filtered[df_filtered["scenario"] == sc]

            st.markdown(f"### 🧪 {sc}")
            fig = plot_tornado(df_sc, sc, column=column)

            st.plotly_chart(fig, use_container_width=False)

            register_fig(
                key=f"tornado_{metric}_{sc}",
                fig=fig,
                tags=["tornado", metric, sc]
            )

    # =====================================================
    # INSIGHTS
    # =====================================================
    st.subheader("📦 Volume & Recovery Insights")

    fig_box = plot_recoverable_box(df_filtered)

    st.plotly_chart(fig_box, use_container_width=True)

    register_fig(
        key=f"recoverable_box_{metric}",
        fig=fig_box,
        tags=["insight", "recoverable", metric]
    )



    fig_inplace = plot_inplace_distribution(df_filtered)

    st.plotly_chart(fig_inplace, use_container_width=True)

    register_fig(
        key=f"inplace_dist_{metric}",
        fig=fig_inplace,
        tags=["insight", "inplace", metric]
    )

    if metric == "QI":

        fig_qi = plot_qi_distribution(df_filtered)

        st.plotly_chart(fig_qi, use_container_width=True)

        register_fig(
            key=f"qi_dist_{metric}",
            fig=fig_qi,
            tags=["insight", "qi"]
        )