import streamlit as st
import numpy as np
import pandas as pd
import numpy_financial as npf

from modules.reservoir.visualization.economics_plots import plot_cashflow, plot_price_sensitivity
from utils.render_cards import render_cards
from utils.state_manager import get_result


def register_fig(key, fig, tags=None):

    if "fig_registry" not in st.session_state:
        st.session_state["fig_registry"] = {}

    st.session_state["fig_registry"][key] = {
        "figure": fig,
        "tags": tags or []
    }

def build_time(t_original, mode):
    t_original = np.array(t_original)

    if mode == "Yearly":
        return np.arange(0, int(t_original[-1]) + 1, 1)

    if mode == "Monthly":
        return np.arange(0, t_original[-1] + 1e-9, 1 / 12)

    return t_original


def render_economics_ui():

    st.subheader("💰 Economics Dashboard")

    # =========================
    # VALIDATION
    # =========================
    t_original = get_result("dca", "time")
    rate_original = get_result("dca", "rate")

    if t_original is None or rate_original is None:
        st.warning("⚠️ Run DCA first")
        return

    # =========================
    # TIME SETTINGS
    # =========================
    with st.expander("⏱ Time Settings", expanded=True):
        time_mode = st.radio(
            "Resolution",
            ["Match DCA", "Yearly", "Monthly"],
            horizontal=True,
            key="economics_time_mode"
        )

    # =========================
    # BUILD TIME + RATE (CLEAN SINGLE PIPELINE)
    # =========================
    t = build_time(t_original, time_mode)
    rate = np.interp(t, t_original, rate_original)
    rate = np.nan_to_num(rate, nan=0.0)

    # =========================
    # INPUT PANEL
    # =========================
    st.markdown("### ⚙️ Economic Assumptions")

    col1, col2, col3 = st.columns(3)

    with col1:
        oil_price = st.number_input("Oil Price ($/bbl)", value=70.0)

    with col2:
        opex = st.number_input("OPEX ($/bbl)", value=10.0)

    with col3:
        capex = st.number_input("CAPEX ($)", value=10_000)

    discount = st.number_input("Discount Rate", value=0.1)
    capex_year = st.number_input("CAPEX Year", value=0.0)

    economic_limit = st.checkbox("Apply Economic Limit")
    run_sensitivity = st.checkbox("Run Price Sensitivity")

    # =========================
    # CORE CALCULATION
    # =========================
    dt = np.diff(t, prepend=t[0])

    production = rate * dt * 365
    revenue = production * oil_price
    cost = production * opex
    cashflow = revenue - cost

    # =========================
    # ECONOMIC LIMIT
    # =========================
    if economic_limit:
        mask = cashflow > 0
        production = production * mask
        revenue = production * oil_price
        cost = production * opex
        cashflow = revenue - cost

    # =========================
    # CAPEX HANDLING (SINGLE SAFE IMPLEMENTATION)
    # =========================
    capex_idx = np.argmin(np.abs(t - capex_year))
    cashflow = cashflow.copy()
    cashflow[capex_idx] -= capex

    # =========================
    # DISCOUNTING
    # =========================
    t_mid = t - dt / 2
    discounted_cf = cashflow / ((1 + discount) ** np.maximum(t_mid, 0))

    cumulative_cf = np.cumsum(cashflow)
    cumulative_dcf = np.cumsum(discounted_cf)

    # =========================
    # PAYOUT
    # =========================
    payout_time = None
    mask = cumulative_cf > 0

    if np.any(mask):
        payout_time = t[np.argmax(mask)]

    # =========================
    # IRR SAFE
    # =========================
    def safe_irr(cf):
        if np.all(cf >= 0) or np.all(cf <= 0):
            return None
        try:
            irr = npf.irr(cf)
            return None if np.isnan(irr) else irr
        except:
            return None

    irr = safe_irr(cashflow)

    # =========================
    # SAVE STATE
    # =========================
    st.session_state.update({
        "cashflow": cashflow,
        "dcf": discounted_cf,
        "econ_t": t,
        "econ_rate": rate
    })

    # =========================
    # METRICS
    # =========================
    metrics = {
        "NPV": f"{cumulative_dcf[-1]:,.0f} $",
        "Revenue": f"{revenue.sum():,.0f} $",
        "Cost": f"{cost.sum():,.0f} $",
        "Payout": f"{payout_time:.2f} yr" if payout_time else "No payout",
        "IRR": f"{irr*100:.1f} %" if irr is not None else "N/A"
    }

    render_cards(metrics, cols_per_row=5)

    # =========================
    # PLOT
    # =========================
    st.markdown("### 📈 Cashflow Analysis")

    fig_cashflow = plot_cashflow(t, cashflow, payout_time, time_mode)

    st.plotly_chart(fig_cashflow)

    register_fig(
        key=f"economics_cashflow_{time_mode.lower()}",
        fig=fig_cashflow,
        tags=["economics", "cashflow", time_mode]
    )
    # =========================
    # TABLE
    # =========================
    with st.expander("📋 Full Economics Table"):

        df = pd.DataFrame({
            "Time": t,
            "Rate": rate,
            "Revenue": revenue,
            "Cost": cost,
            "Cashflow": cashflow,
            "Discounted CF": discounted_cf,
            "Cumulative CF": cumulative_cf,
            "Cumulative DCF": cumulative_dcf
        })

        st.dataframe(df, use_container_width=True)

    # =========================
    # SENSITIVITY
    # =========================
    fig_sens = None

    if run_sensitivity:
        prices = np.linspace(oil_price * 0.5, oil_price * 1.5, 10)
        npvs = []

        for p in prices:
            rev = rate * p * dt * 365
            cf = rev - cost
            cf[capex_idx] -= capex

            dcf_tmp = cf / ((1 + discount) ** np.maximum(t_mid, 0))
            npvs.append(np.sum(dcf_tmp))

        fig_sens = plot_price_sensitivity(
            prices,
            npvs,
            title=f"NPV Sensitivity ({time_mode})",
            time_mode=time_mode
        )

        st.plotly_chart(fig_sens, use_container_width=True)

    # 🔥 ALWAYS REGISTER (IMPORTANT)
    if fig_sens is not None:
        register_fig(
            key=f"economics_sensitivity_{time_mode}",
            fig=fig_sens,
            tags=["economics", "sensitivity", time_mode]
        )