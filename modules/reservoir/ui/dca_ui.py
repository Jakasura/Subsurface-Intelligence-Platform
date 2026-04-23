import streamlit as st
import numpy as np
import pandas as pd

from modules.reservoir.core.dca import (
    compute_decline,
    cumulative_production,
    estimate_eur
)
from modules.reservoir.core.compute_qi_from_reservoir_properties import compute_qi_from_reservoir_properties
from modules.reservoir.visualization.dca_plots import (
    plot_dca_rate,
    plot_dca_cum
)

from utils.state_manager import set_result
from utils.render_cards import render_cards

def render_dca_ui():

    st.subheader("📉 Production Forecast (DCA)")

    source = st.radio(
        "Rate Source",
        ["Manual", "From Monte Carlo"],
        horizontal=True
    )

    # =========================
    # DEFAULT VALUES
    # =========================
    qi_default = 1000

    # =========================
    # MONTE CARLO INJECTION
    # =========================
    if source == "From Monte Carlo":

        df_mc = st.session_state.get("mc_df")

        if df_mc is None or df_mc.empty:
            st.warning("No Monte Carlo data available")
            qi_default = 1000

        else:
            # =========================
            # SELECT SCENARIO
            # =========================
            scenarios = df_mc["scenario"].unique()

            selected_sc = st.selectbox(
                "Select Scenario",
                scenarios,
                key="dca_scenario_select"
            )

            # =========================
            # FILTER DATA
            # =========================
            df_sc = df_mc[df_mc["scenario"] == selected_sc]

            qi_samples = df_sc["qi"].dropna()

            if qi_samples.empty:
                st.warning(f"QI not available for scenario: {selected_sc}")
                qi_default = 1000

            if qi_samples.empty:
                st.warning("QI from Monte Carlo is empty → fallback to default (1000)")

            else:
                # =========================
                # QI SELECTION MODE
                # =========================
                mode = st.radio(
                    "QI Selection",
                    ["P50", "P10", "P90", "Mean"],
                    horizontal=True
                )

                if mode == "P50":
                    qi_default = np.percentile(qi_samples, 50)

                elif mode == "P10":
                    qi_default = np.percentile(qi_samples, 90)   # ✅ FIX

                elif mode == "P90":
                    qi_default = np.percentile(qi_samples, 10)   # ✅ FIX

                else:
                    qi_default = qi_samples.mean()

                st.info(
                    f"Using Monte Carlo ({selected_sc} - {mode}) → "
                    f"Estimated qi: {qi_default:,.0f} bbl/day"
                )

    col1, col2 = st.columns(2)

    # =========================
    # INPUT
    # =========================
    with col1:
        qi = st.number_input(
            "Initial Rate (bbl/day)",
            value=float(qi_default)
        )

        di = st.number_input("Decline Rate (/year)", value=0.2)

        model = st.selectbox(
            "Decline Model",
            ["exponential", "hyperbolic", "harmonic"]
        )

        b_factor = None
        if model == "hyperbolic":
            b_factor = st.slider("b-factor", 0.1, 2.0, 0.8)

    with col2:
        years = st.slider("Forecast Period (years)", 1, 30, 10)
        n_points = st.slider("Time Resolution", 50, 500, 100)

    # =========================
    # TIME ARRAY
    # =========================
    t = np.linspace(0, years, n_points)

    # =========================
    # COMPUTE
    # =========================
    rate = compute_decline(qi, di, t, model=model, b=b_factor)
    cum = cumulative_production(rate, t)
    eur = estimate_eur(rate, t)

    # 🔥 SAVE STATE (CRITICAL)
    set_result("dca", "rate", rate)
    set_result("dca", "time", t)
    set_result("dca", "cum", cum)
    set_result("dca", "eur", eur)

    # =========================
    # METRICS
    # =========================
    metrics = {
        "qi (Initial Rate)": f"{qi:,.0f} bbl/d",
        "q_end (Final Rate)": f"{rate[-1]:,.0f} bbl/d",
        "EUR (Estimated)": f"{eur:,.0f} bbl",
    }

    render_cards(metrics, cols_per_row=3)
    # =========================
    # PLOTS
    # =========================
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📉 Rate Forecast")
        st.plotly_chart(
            plot_dca_rate(t, rate),
            use_container_width=False
        )
    with col2:
        st.subheader("📈 Cumulative Production")
        st.plotly_chart(
            plot_dca_cum(t, cum),
            use_container_width=False
        )

    # =========================
    # TABLE
    # =========================
    with st.expander("📋 Forecast Data"):
        df = pd.DataFrame({
            "Time (years)": t,
            "Rate (bbl/day)": rate,
            "Cumulative (bbl)": cum
        })
        st.dataframe(df, use_container_width=True)