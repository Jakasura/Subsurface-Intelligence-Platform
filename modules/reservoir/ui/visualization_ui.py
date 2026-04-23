import streamlit as st
from modules.reservoir.visualization.tornado_plots import plot_tornado
from modules.reservoir.core.uncertainty import compute_percentiles
from utils.render_cards import render_cards
from modules.reservoir.visualization.montecarlo_plots import plot_histogram, plot_overlay_histogram

def render_visualization_ui(df):

    df = st.session_state.get("mc_df")

    if df is None:
        st.warning("Run Monte Carlo first")
        return

    st.subheader("📊 Visualization")

    # =========================
    # METRIC SWITCH (🔥 NEW)
    # =========================
    metric = st.radio(
        "Select Metric",
        ["OIIP", "QI"],
        horizontal=True
    )

    column = "oiip" if metric == "OIIP" else "qi"

    # remove NaN for qi safety
    df = df.dropna(subset=[column])

    # =====================================================
    # VISUALIZATION MODE
    # =====================================================
    # st.subheader("📊 Visualization Mode")

    viz_mode = st.radio(
        "View Mode",
        ["Single Scenario", "Compare Scenarios"],
        horizontal=True,
        key="sensitivity_viz_mode"
    )

    scenarios = df["scenario"].unique()

    # =====================================================
    # SINGLE SCENARIO (ONE STATE ONLY)
    # =====================================================
    if viz_mode == "Single Scenario":

        sc_name = st.selectbox("Scenario", scenarios, key="shared_sc")

        df_sc = df[df["scenario"] == sc_name]

        # 🔥 universal percentile
        percentiles = compute_percentiles(df_sc[column])

        # =========================
        # CARDS
        # =========================
        st.subheader(f"📊 {metric} Key Metrics")

        c1, c2, c3 = st.columns(3)

        with c1:
            render_cards({"P10": f"{percentiles['P10']:,.0f}"})
        with c2:
            render_cards({"P50": f"{percentiles['P50']:,.0f}"})
        with c3:
            render_cards({"P90": f"{percentiles['P90']:,.0f}"})

        st.divider()

        # =========================
        # HISTOGRAM
        # =========================
        st.plotly_chart(
            plot_histogram(df_sc, percentiles, sc_name, column=column),
            use_container_width=True,
            key=f"{column}_histogram_single"
        )

    # =====================================================
    # COMPARE MODE
    # =====================================================
    else:

        compare = st.multiselect(
            "Compare Scenarios",
            scenarios,
            default=list(scenarios),
            key="compare_scenarios_selector"
        )

        if not compare:
            st.warning("Select at least one scenario")
            return

        # =========================
        # CARDS PER SCENARIO
        # =========================
        st.subheader("📊 Key Metrics & Histogram")

        for sc in compare:

            df_sc = df[df["scenario"] == sc]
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

        # =========================
        # HISTOGRAM COMPARE
        # =========================
        df_cmp = df[df["scenario"].isin(compare)]

        st.plotly_chart(
            plot_overlay_histogram(df_cmp, column=column),
            use_container_width=True
        )

    st.divider()
    # =====================================================
    # SENSITIVITY (SYNCED WITH MODE)
    # =====================================================
    st.subheader("📊 Sensitivity Analysis")
    if viz_mode == "Single Scenario":
        fig = plot_tornado(df_sc, sc_name, column=column)
        st.plotly_chart(fig, use_container_width=False)

    else:

        for sc in compare:
            df_sc = df[df["scenario"] == sc]
            st.markdown(f"### 🧪 {sc}")
            fig = plot_tornado(df_sc, sc, column=column)
            st.plotly_chart(fig, use_container_width=False)