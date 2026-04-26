import streamlit as st
import numpy as np
import pandas as pd
from datetime import datetime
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

def build_dca_context(source, model, scenario=None, qi_mode=None):

    model_label = model.title()

    if source == "From Monte Carlo":
        return f"{model_label} | From Monte Carlo | {scenario} | {qi_mode}"
    
    return f"{model_label} | Manual"

def make_dca_key(metric, model, source, scenario=None, qi_mode=None):

    base_source = "mc" if source == "From Monte Carlo" else "manual"

    parts = [
        "dca",
        metric,
        model,
        base_source,
        scenario,
        qi_mode
    ]

    # buang None biar clean
    parts = [p for p in parts if p]

    return "_".join(parts)

def register_fig(key, fig, tags=None):

    if "fig_registry" not in st.session_state:
        st.session_state["fig_registry"] = {}

    st.session_state["fig_registry"][key] = {
        "figure": fig,
        "tags": tags or []
    }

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
    # SAFE DEFAULTS
    # =========================
    selected_sc = None
    mode = None

    # =========================
    # MONTE CARLO INJECTION (UPGRADED)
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

            # =========================
            # SAFE QI COLUMN SELECTION (NEW)
            # =========================
            qi_map = {
                "QI Oil": "qi_oil",
                "QI Gas": "qi_gas",
                "QI Total": "qi_total"
            }

            # default fallback
            available_qi_cols = [c for c in qi_map.values() if c in df_sc.columns]

            # if nothing exists → fallback legacy
            if len(available_qi_cols) == 0:
                qi_col = "qi" if "qi" in df_sc.columns else None
            else:
                qi_col = "qi_total" if "qi_total" in available_qi_cols else available_qi_cols[-1]

            # =========================
            # HANDLE MISSING COLUMN SAFELY
            # =========================
            if qi_col is None:
                st.warning(f"No QI column found in scenario: {selected_sc}")
                qi_samples = pd.Series(dtype=float)
            else:
                qi_samples = df_sc[qi_col].dropna()

            # =========================
            # EMPTY HANDLING
            # =========================
            if qi_samples.empty:
                st.warning(f"QI not available for scenario: {selected_sc}")
                st.warning("QI from Monte Carlo is empty → fallback to default (1000)")
                qi_default = 1000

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
                    qi_default = np.percentile(qi_samples, 90)

                elif mode == "P90":
                    qi_default = np.percentile(qi_samples, 10)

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

    scenario = None
    qi_mode = None

    if source == "From Monte Carlo" and selected_sc is not None:
        scenario = selected_sc
        qi_mode = mode

    # 🔥 SAVE STATE (CRITICAL)
    set_result("dca", "rate", rate)
    set_result("dca", "time", t)
    set_result("dca", "cum", cum)
    set_result("dca", "eur", eur)

    set_result("dca", "context", {
        "time": t,
        "rate": rate,
        "model": model,
        "di": di,              # 🔥 penting
        "b_factor": b_factor,  # 🔥 penting
        "source": source,
        "scenario": scenario,
        "qi_mode": qi_mode,
        "fluid_type": "oil",  # 🔥 future proof
    })

    dca_key = make_dca_key(
        "full",
        model,
        source,
        scenario,
        qi_mode
    )

    if "dca_store" not in st.session_state:
        st.session_state["dca_store"] = {}

    # =========================
    # SAVE / RESET CONTROLS
    # =========================
    btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)

    with btn_col1:
        if st.button("💾 Save DCA Case", use_container_width=True):

            st.session_state["dca_store"][dca_key] = {
                "time": t,
                "rate": rate,
                "cum": cum,
                "eur": eur,

                "qi": qi,
                "di": di,
                "years": years,
                "n_points": n_points,

                "model": model,
                "b_factor": b_factor,

                "scenario": scenario,
                "qi_mode": qi_mode,
                "source": source,

                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            st.success(f"DCA case saved: {dca_key}")

    with btn_col2:
        dca_store = st.session_state.get("dca_store", {})
        selected_cases = st.multiselect(
            "Select DCA case(s) to delete",
            options=list(dca_store.keys()),
            label_visibility="collapsed"
        )
    with btn_col3:
        if st.button("🗑 Delete Selected DCA", use_container_width=True):

            if not selected_cases:
                st.warning("No DCA selected.")
            else:
                for key in selected_cases:
                    if key in st.session_state["dca_store"]:
                        del st.session_state["dca_store"][key]

                st.success(f"Deleted {len(selected_cases)} DCA case(s)")
                st.rerun()

    with btn_col4:
        if st.button("🗑 Reset All DCA", use_container_width=True):

            # =========================
            # REMOVE SAVED CASES
            # =========================
            st.session_state["dca_store"] = {}

            # =========================
            # REMOVE CURRENT DCA RESULTS
            # =========================
            if "results" in st.session_state:
                if "dca" in st.session_state["results"]:
                    del st.session_state["results"]["dca"]

            # =========================
            # REMOVE LEGACY DIRECT STATE
            # =========================
            for key in [
                "cashflow",
                "dcf",
                "econ_t",
                "econ_rate",
                "economics_table"
            ]:
                if key in st.session_state:
                    del st.session_state[key]

            # =========================
            # REMOVE DCA FIGURES ONLY
            # =========================
            if "fig_registry" in st.session_state:
                dca_keys_to_delete = [
                    k for k in st.session_state["fig_registry"]
                    if str(k).startswith("dca")
                ]

                for k in dca_keys_to_delete:
                    del st.session_state["fig_registry"][k]

            st.success("All DCA saved cases + state reset successfully")

            st.rerun()

    # =========================
    # DCA STORE TABLE PREVIEW
    # =========================
    st.markdown("## 📋 Saved DCA Cases")

    dca_store = st.session_state.get("dca_store", {})

    if len(dca_store) == 0:
        st.info("No saved DCA cases yet.")
    else:
        rows = []

        for key, v in dca_store.items():
            rows.append({
                "Key": key,
                "Model": v.get("model"),
                "Source": v.get("source"),
                "Scenario": v.get("scenario"),
                "QI Mode": v.get("qi_mode"),
                "QI (bbl/d)": v.get("qi"),
                "DI (/yr)": v.get("di"),
                "Years": v.get("years"),
                "Time Resolution": v.get("n_points"),
                "EUR (bbl)": v.get("eur"),
                "Created At": v.get("created_at"),
            })

        df_dca_store = pd.DataFrame(rows)

        st.dataframe(
            df_dca_store,
            use_container_width=True,
            hide_index=True
        )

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
    fig_rate = plot_dca_rate(
        t,
        rate,
        model=model,
        source=source,
        scenario=scenario,
        qi_mode=qi_mode
    )

    fig_cum = plot_dca_cum(
        t,
        cum,
        model=model,
        source=source,
        scenario=scenario,
        qi_mode=qi_mode
    )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📉 Rate Forecast")
        st.plotly_chart(fig_rate)
    with col2:
        st.subheader("📈 Cumulative Production")
        st.plotly_chart(fig_cum)

    register_fig(
        key=make_dca_key(
            "rate",
            model,
            source,
            scenario,
            qi_mode
        ),
        fig=fig_rate,
        tags=["dca", "rate", model, source]
    )

    register_fig(
        key=make_dca_key(
            "cum",
            model,
            source,
            scenario,
            qi_mode
        ),
        fig=fig_cum,
        tags=["dca", "cumulative", model, source]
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
