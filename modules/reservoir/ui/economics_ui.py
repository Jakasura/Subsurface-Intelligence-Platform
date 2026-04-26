# =========================
# 🔥 PRODUCTION-GRADE ECONOMICS UI UPGRADE
# CAPEX Scenario + Event Type + Plot Integration
# WITHOUT removing existing features
# =========================

import streamlit as st
import numpy as np
import pandas as pd
import numpy_financial as npf

from modules.reservoir.visualization.economics_plots import plot_cashflow, plot_price_sensitivity
from utils.render_cards import render_cards

# =========================
# FIG REGISTRY
# =========================
def register_fig(key, fig, tags=None):

    if "fig_registry" not in st.session_state:
        st.session_state["fig_registry"] = {}

    st.session_state["fig_registry"][key] = {
        "figure": fig,
        "tags": tags or []
    }


# =========================
# TIME BUILDER
# =========================
def build_time(t_original, mode):
    t_original = np.array(t_original)

    if mode == "Yearly":
        return np.arange(0, int(t_original[-1]) + 1, 1)

    if mode == "Monthly":
        return np.arange(0, t_original[-1] + 1e-9, 1 / 12)

    return t_original


capex_defaults = {
    "Initial Drilling": 5_000_000,
    "Facilities": 2_000_000,
    "Workover": 500_000,
    "Artificial Lift": 300_000,
    "Compression": 1_000_000,
    "Recompletion": 800_000,
    "Expansion": 3_000_000,
    "Abandonment": 500_000,
    "Custom": 100_000
}

if "economics_store" not in st.session_state:
    st.session_state["economics_store"] = {}

if "economics_run_count" not in st.session_state:
    st.session_state["economics_run_count"] = 0

# =========================
# MAIN UI
# =========================
def render_economics_ui():

    st.subheader("💰 Economics Dashboard")

    # =========================
    # VALIDATION
    # =========================
    dca_store = st.session_state.get("dca_store", {})
    if not dca_store:
        st.warning("⚠️ No DCA results available")
        return

    # =========================
    # TIME SETTINGS
    # =========================
    with st.expander("⏱ Time Settings", expanded=True):

        time_mode = st.radio(
            "Resolution",
            ["Match DCA", "Yearly", "Monthly"],
            horizontal=True,
            help="""
Controls economic timeline granularity:
• Match DCA → Original DCA timestep
• Yearly → Annual aggregation
• Monthly → Monthly resolution

Higher resolution = more detailed payout + CAPEX timing.
"""
        )

        mc_keys = [k for k, v in dca_store.items() if v["source"] == "From Monte Carlo"]
        manual_keys = [k for k, v in dca_store.items() if v["source"] == "Manual"]

        source_type = st.radio(
            "DCA Source",
            ["From Monte Carlo", "Manual"],
            horizontal=True,
            help="""
    Selects decline curve origin:
    • From Monte Carlo → Probabilistic simulation cases
    • Manual → User-defined deterministic DCA
    """
        )

        keys = mc_keys if source_type == "From Monte Carlo" else manual_keys

        if not keys:
            st.warning(f"No {source_type} DCA available")
            st.stop()

        selected_key = st.selectbox(
            "Select DCA Case",
            keys,
            help="""
    Choose the decline case used for economic calculations.
    This determines production profile, EUR reference, and rate forecast.
    """
        )
        dca_ctx = dca_store[selected_key]

        st.info(f"Using DCA: {selected_key}")

    # =========================
    # INPUTS
    # =========================
    st.markdown("### ⚙️ Economic Assumptions")

    col1, col2, col3 = st.columns(3)

    with col1:
        oil_price = st.number_input(
            "Oil Price ($/bbl)",
            value=70.0,
            help="""
    Forecasted selling price per barrel.
    Used directly in gross revenue:
    Revenue = Production × Oil Price × NRI × (1 - Royalty)
    """
        )

    with col2:
        opex = st.number_input(
            "OPEX ($/bbl)",
            value=10.0,
            help="""
    Operating expense per produced barrel.
    Includes lifting, processing, and field operating costs.
    Cost = Production × OPEX × Working Interest
    """
        )

    with col3:
        discount = st.number_input(
            "Discount Rate",
            value=0.1,
            help="""
        Annual discount factor for NPV.
        Example:
        0.10 = 10%
        0.15 = 15%

        DCF = Cashflow / (1 + discount)^time
        """
        )

    # =========================
    # CAPEX SCENARIO SYSTEM
    # =========================
    with st.expander("🏗 CAPEX Schedule", expanded=True):

        st.markdown("### CAPEX Strategy")

        capex_mode = st.radio(
            "CAPEX Mode",
            ["Single Scenario", "Multi-Event Scenario"],
            horizontal=True,
            help="""
• Single Scenario → Only initial drilling
• Multi-Event Scenario → Multiple staged investments across project life
Recommended for industry-grade field development.
"""
        )

        capex_types = [
            "Initial Drilling",
            "Facilities",
            "Workover",
            "Artificial Lift",
            "Compression",
            "Recompletion",
            "Expansion",
            "Abandonment",
            "Custom"
        ]

        n_capex = 1 if capex_mode == "Single Scenario" else st.number_input(
            "Number of CAPEX Events",
            min_value=1,
            max_value=10,
            value=3,
            help="""
Examples:
Year 0 → Initial Drilling
Year 2 → Workover
Year 5 → Compression Upgrade
"""
        )

        capex_schedule = []

        for i in range(int(n_capex)):

            st.markdown(f"#### CAPEX Event #{i+1}")

            c1, c2, c3 = st.columns(3)

            with c1:
                cap_type = st.selectbox(
                    f"Type #{i+1}",
                    capex_types,
                    index=0 if i == 0 else min(i, len(capex_types)-1),
                    key=f"cap_type_{i}",
                    help="CAPEX category for reporting + plot annotation."
                )

            with c2:
                t_cap = st.number_input(
                    f"Year #{i+1}",
                    value=float(i * 2),
                    key=f"cap_t_{i}",
                    help="When this CAPEX occurs."
                )

            with c3:
                default_capex = capex_defaults.get(cap_type, 100_000)

                cap_val = st.number_input(
                    f"CAPEX #{i+1}",
                    value=default_capex,
                    key=f"cap_v_{i}"
                )

            capex_schedule.append({
                "type": cap_type,
                "year": t_cap,
                "value": cap_val
            })

        # CAPEX TABLE
        capex_df = pd.DataFrame(capex_schedule)

        st.dataframe(
            capex_df.rename(columns={
                "type": "CAPEX Type",
                "year": "Year",
                "value": "Amount ($)"
            }),
            use_container_width=True
        )

        st.caption("""
Industry Logic:
Only CAPEX events entered here are included in economics.
If only Initial Drilling is entered → only that CAPEX is calculated.
If multiple events are entered → all are deducted at their scheduled years.
""")

    # =========================
    # FISCAL TERMS
    # =========================
    with st.expander("📊 Fiscal Terms"):

        WI = st.number_input(
            "Working Interest",
            value=0.8,
            help="""
    Project ownership share paying CAPEX/OPEX.
    Example:
    0.80 = You pay 80% of project costs
    """
        )

        NRI = st.number_input(
            "Net Revenue Interest",
            value=0.75,
            help="""
    Revenue share after royalties/burdens.
    Example:
    0.75 = You receive 75% of gross revenue
    """
        )

        royalty = st.number_input(
            "Royalty",
            value=0.1,
            help="""
    Royalty fraction deducted from gross revenue before NRI.
    Example:
    0.10 = 10% royalty burden
    """
        )

        tax = st.number_input(
            "Tax Rate",
            value=0.3,
            help="""
    Tax applied only when pre-tax cashflow is positive.
    Example:
    0.30 = 30% tax
    """
        )

    # =========================
    # OPTIONS
    # =========================
    economic_limit = st.checkbox(
        "Apply Economic Limit",
        help="""
    Stops production once operating cashflow becomes negative.
    Uses:
    Operating CF = Revenue - OPEX - Tax

    Purpose:
    Prevents unrealistic production beyond profitable life.
    """
    )

    run_sensitivity = st.checkbox(
        "Run Price Sensitivity",
        help="""
    Runs oil price sensitivity from 50% to 150% of selected oil price.
    Output:
    • NPV vs Oil Price curve
    Useful for break-even and price exposure analysis.
    """
    )

    # =========================
    # DISPLAY HELP (optional section)
    # =========================
    st.caption("""
    📘 Key Output Definitions:
    • NPV → Discounted total project value
    • Revenue → Total net sales income
    • Cost → Total operating expense
    • Payout → Time to recover investment
    • IRR → Internal rate of return
    • EUR → Estimated ultimate recovery
    """)

    st.session_state["WI"] = WI
    st.session_state["NRI"] = NRI
    st.session_state["royalty"] = royalty
    st.session_state["tax"] = tax

    st.session_state["economic_limit"] = economic_limit
    st.session_state["run_sensitivity"] = run_sensitivity

    # =========================
    # BASE DCA
    # =========================
    t_base = np.array(dca_ctx["time"])
    rate_base = np.array(dca_ctx["rate"])

    production_base = (
        (rate_base[:-1] + rate_base[1:]) / 2
        * np.diff(t_base)
        * 365
    )
    production_base = np.insert(production_base, 0, 0)

    # =========================
    # CORE ECONOMICS
    # =========================
    revenue_base = production_base * oil_price * NRI * (1 - royalty)
    cost_base = production_base * opex * WI

    pre_tax_cf = revenue_base - cost_base
    tax_amount = np.maximum(pre_tax_cf, 0) * tax

    operating_cf = revenue_base - cost_base - tax_amount
    cashflow_base = operating_cf.copy()

    # =========================
    # APPLY CAPEX EVENTS
    # =========================
    for event in capex_schedule:
        idx = np.argmin(np.abs(t_base - event["year"]))
        cashflow_base[idx] -= event["value"]

    # =========================
    # DISCOUNT
    # =========================
    dt_base = np.diff(t_base, prepend=t_base[0])
    t_mid_base = t_base - dt_base / 2
    dcf_base = cashflow_base / ((1 + discount) ** np.maximum(t_mid_base, 0))

    # =========================
    # ECONOMIC LIMIT
    # =========================
    if economic_limit:
        neg_mask = operating_cf < 0

        if np.any(neg_mask):
            idx_limit = np.argmax(neg_mask)

            production_base[idx_limit:] = 0
            revenue_base[idx_limit:] = 0
            cost_base[idx_limit:] = 0
            operating_cf[idx_limit:] = 0
            cashflow_base[idx_limit:] = 0
            dcf_base[idx_limit:] = 0

    economic_limit_time = None
    if economic_limit:
        neg_mask = operating_cf < 0
        if np.any(neg_mask):
            idx_limit = np.argmax(neg_mask)
            economic_limit_time = t_base[idx_limit]

    # =========================
    # DISPLAY RESAMPLED
    # =========================
    t = build_time(t_base, time_mode)
    rate = np.interp(t, t_base, rate_base)

    dt = np.diff(t, prepend=t[0])
    production = rate * dt * 365

    revenue = production * oil_price * NRI * (1 - royalty)
    cost = production * opex * WI

    pre_tax = revenue - cost
    tax_disp = np.maximum(pre_tax, 0) * tax

    cashflow = pre_tax - tax_disp
    discounted_cf_display = cashflow / ((1 + discount) ** np.maximum(t, 0))

    capex_display = np.zeros_like(t)
    capex_labels_display = np.array([""] * len(t), dtype=object)

    for event in capex_schedule:
        valid_idx = np.where(np.isclose(t, event["year"], atol=max(np.diff(t).mean()/2, 0.01)))[0]
        if len(valid_idx):
            idx = valid_idx[0]
            cashflow[idx] -= event["value"]
            capex_display[idx] += event["value"]

        if capex_labels_display[idx]:
            capex_labels_display[idx] += f", {event['type']}"
        else:
            capex_labels_display[idx] = event["type"]
    if economic_limit and economic_limit_time is not None:
        shut_mask = t >= economic_limit_time
        production[shut_mask] = 0
        revenue[shut_mask] = 0
        cost[shut_mask] = 0
        pre_tax[shut_mask] = 0
        tax_disp[shut_mask] = 0
        cashflow[shut_mask] = 0

    discounted_cf_display = cashflow / ((1 + discount) ** np.maximum(t, 0))

    # =========================
    # FINAL ECONOMIC METRICS (FIX SCOPE ERROR)
    # =========================
    npv_final = discounted_cf_display.sum()

    cumulative_cf = np.cumsum(cashflow)
    payout_time = None

    mask = cumulative_cf > 0
    if np.any(mask):
        idx = np.argmax(mask)
        if idx > 0:
            t1, t2 = t[idx-1], t[idx]
            cf1, cf2 = cumulative_cf[idx-1], cumulative_cf[idx]
            payout_time = t1 + (0 - cf1) * (t2 - t1) / (cf2 - cf1)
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
    # EUR VALIDATION
    # =========================
    eur_calc = production_base.sum()
    eur_ref = dca_ctx.get("eur")

    # =========================
    # 🚀 RUN / SAVE + RESET CONTROL
    # Add this AFTER options section (before BASE DCA)
    # =========================
    st.markdown("### ▶️ Execution Control")

    ctrl_col1, ctrl_col2, ctrl_col3, ctrl_col4 = st.columns([1, 1, 1, 1])

    # SAVE BUTTON
    with ctrl_col1:
        run_economics = st.button(
            "▶️ Run / Save Economics",
            use_container_width=True,
            type="primary",
            help="""
    Run economics using current assumptions and save all outputs into session_state.
    This prevents auto-refresh recalculation until explicitly re-run.
    """
        )

    # DELETE SELECTED
    with ctrl_col2:

        saved_cases = list(st.session_state.get("economics_store", {}).keys())

        delete_target = st.selectbox(
            "Delete Selected Case",
            options=["-- Select Case --"] + saved_cases,
            key="delete_econ_case",
            label_visibility="collapsed"
        )
    with ctrl_col3:
        delete_selected = st.button(
            "❌ Delete Selected",
            use_container_width=True,
            disabled=(delete_target == "-- Select Case --")
        )

    # RESET ALL
    with ctrl_col4:
        reset_economics = st.button(
            "🗑 Reset All",
            use_container_width=True,
            help="""
    Clear saved economics outputs from session_state.
    Use when switching scenarios or starting fresh.
    """
        )


    # =========================
    # DELETE SELECTED LOGIC
    # =========================
    if delete_selected:

        if (
            delete_target != "-- Select Case --"
            and "economics_store" in st.session_state
            and delete_target in st.session_state["economics_store"]
        ):

            # Delete selected economics case
            del st.session_state["economics_store"][delete_target]

            # Delete related figs if exists
            if "fig_registry" in st.session_state:
                fig_keys = [
                    fk for fk in list(st.session_state["fig_registry"].keys())
                    if delete_target.lower().replace(" ", "_") in fk.lower()
                ]
                for fk in fig_keys:
                    del st.session_state["fig_registry"][fk]

            # If deleted case was active summary
            active_summary = st.session_state.get("economics_summary", {})
            if active_summary.get("run_id") == delete_target:

                for k in [
                    "cashflow",
                    "dcf",
                    "econ_t",
                    "econ_rate",
                    "economics_table",
                    "economics_summary",
                    "economics_run_flag"
                ]:
                    if k in st.session_state:
                        del st.session_state[k]

            st.success(f"✅ {delete_target} deleted successfully")
            st.rerun()


    # =========================
    # RESET ALL LOGIC
    # =========================
    if reset_economics:

        keys_to_remove = [
            "cashflow",
            "dcf",
            "econ_t",
            "econ_rate",
            "economics_table",
            "economics_summary",
            "economics_run_flag"
        ]

        for k in keys_to_remove:
            if k in st.session_state:
                del st.session_state[k]

        # Remove all economics scenarios
        st.session_state["economics_store"] = {}
        st.session_state["economics_run_count"] = 0

        # Cleanup economics figures
        if "fig_registry" in st.session_state:
            fig_keys = [
                fk for fk in list(st.session_state["fig_registry"].keys())
                if "economics" in fk.lower()
            ]
            for fk in fig_keys:
                del st.session_state["fig_registry"][fk]

        st.success("✅ All economics scenarios reset successfully")
        st.stop()

    df = pd.DataFrame({
        "Time": t,
        "Rate": rate,
        "Production": production,
        "Revenue": revenue,
        "OPEX": cost,
        "CAPEX": capex_display,
        "Pre-Tax CF": pre_tax,
        "Tax": tax_disp,
        "Net Cashflow": cashflow,
        "Discounted CF": discounted_cf_display,
        "Cumulative CF": np.cumsum(cashflow),
        "Cumulative DCF": np.cumsum(discounted_cf_display),
        "CAPEX Event": capex_labels_display
    })

    # =========================
    # SAVE LOGIC
    # =========================
    if run_economics:

        st.session_state["economics_run_count"] = st.session_state.get("economics_run_count", 0) + 1
        econ_case_id = f"ECON CASE {st.session_state['economics_run_count']:02d}"

        economics_package = {
            "selected_dca": selected_key,
            "source_type": source_type,
            "time_mode": time_mode,

            # assumptions
            "oil_price": oil_price,
            "opex": opex,
            "discount": discount,
            "WI": WI,
            "NRI": NRI,
            "royalty": royalty,
            "tax": tax,

            # outputs
            "npv": npv_final,
            "irr": irr,
            "payout": payout_time,
            "eur": eur_calc,

            # schedule
            "capex_schedule": capex_schedule,
            "total_capex": sum(x["value"] for x in capex_schedule),

            "economic_limit": economic_limit,
            "run_sensitivity": run_sensitivity,

            # arrays
            "cashflow": cashflow.copy(),
            "dcf": discounted_cf_display.copy(),
            "econ_t": t.copy(),
            "econ_rate": rate.copy(),

            # table
            "economics_table": df.copy(),

            # metadata
            "run_id": econ_case_id
        }

        # Save without overwrite
        st.session_state["economics_store"][econ_case_id] = economics_package

        # Active scenario
        st.session_state.update({
            "cashflow": cashflow,
            "dcf": discounted_cf_display,
            "econ_t": t,
            "econ_rate": rate,
            "economics_table": df,
            "economics_summary": economics_package,
            "economics_run_flag": True
        })

        st.success(f"✅ {econ_case_id} saved successfully")
        st.rerun()

    # =========================
    # OPTIONAL: DISPLAY SAVED ECONOMICS HISTORY
    # Tambahkan setelah save block
    # =========================
    if st.session_state.get("economics_store"):

        st.markdown("### 📚 Saved Economics Scenarios")

        econ_summary_rows = []

        for case_name, econ_data in st.session_state["economics_store"].items():

            econ_summary_rows.append({
                "Economics Case": case_name,
                "DCA Case": econ_data["selected_dca"],
                "Source": econ_data["source_type"],
                "Time Mode": econ_data["time_mode"],
                "NPV ($)": econ_data["npv"],
                "IRR": econ_data["irr"] * 100 if econ_data["irr"] is not None else None,
                "Payout (yr)": econ_data["payout"],
                "EUR": econ_data["eur"],
                "Oil Price": econ_data["oil_price"],
                "Total CAPEX": econ_data["total_capex"]
            })

        econ_history_df = pd.DataFrame(econ_summary_rows)

        st.dataframe(
            econ_history_df,
            use_container_width=True
        )
        
    # =========================
    # REQUIRE MANUAL RUN
    # =========================
    if not run_economics and "economics_run_flag" not in st.session_state:
        st.info("⚡ Adjust assumptions, then click **Run / Save Economics**")
        return

    if eur_ref:
        error = abs(eur_calc - eur_ref) / eur_ref
        if error > 0.05:
            st.warning(f"⚠️ EUR mismatch: {error*100:.1f}%")

    # =========================
    # SANITY CHECK
    # =========================
    if revenue_base.sum() > production_base.sum() * oil_price * 1.05:
        st.error("🚨 Revenue exceeds theoretical maximum")

    if irr is not None and irr > 10:
        st.warning("⚠️ IRR unusually high")

    npv_final = discounted_cf_display.sum()

    metrics = {
        "NPV": f"{npv_final:,.0f} $",
        "Revenue": f"{revenue.sum():,.0f} $",
        "Cost": f"{cost.sum():,.0f} $",
        "Payout": f"{payout_time:.2f} yr" if payout_time else "No payout",
        "IRR": f"{irr*100:.1f} %" if irr is not None else "N/A",
        "Total CAPEX": f"{sum(x['value'] for x in capex_schedule):,.0f} $"
    }
    render_cards(metrics, cols_per_row=3)

    st.subheader("🛢 Reserves")

    eur_metrics = {
        "EUR (Integrated)": f"{eur_calc:,.0f} bbl"
    }

    if eur_ref:
        eur_metrics["EUR (DCA)"] = f"{eur_ref:,.0f} bbl"

    render_cards(eur_metrics, cols_per_row=2)

    # =========================
    # PLOT
    # =========================
    st.markdown("### 📈 Cashflow Analysis")
    fig_cashflow = plot_cashflow(
        t=t,
        cashflow=cashflow,
        payout_time=payout_time,
        time_mode=time_mode,
        capex=capex_display,
        capex_labels=capex_labels_display
    )

    st.plotly_chart(fig_cashflow)

    register_fig(
        key=f"economics_cashflow_{time_mode.lower()}",
        fig=fig_cashflow,
        tags=["economics", "cashflow", time_mode, "capex"]
    )

    # =========================
    # TABLE
    # =========================
    with st.expander("📋 Full Economics Table"):
        st.dataframe(df, use_container_width=True)

    # =========================
    # SAVE ONLY WHEN RUN BUTTON CLICKED
    # =========================
    if run_economics:

        st.session_state.update({
            "cashflow": cashflow,
            "dcf": discounted_cf_display,
            "econ_t": t,
            "econ_rate": rate,
            "economics_table": df,

            # Summary snapshot
            "economics_summary": {
                "selected_dca": selected_key,
                "source_type": source_type,
                "time_mode": time_mode,
                "oil_price": oil_price,
                "opex": opex,
                "discount": discount,
                "npv": npv_final,
                "irr": irr,
                "payout": payout_time,
                "eur": eur_calc,
                "capex_schedule": capex_schedule,
                "total_capex": sum(x["value"] for x in capex_schedule)
            },

            # execution flag
            "economics_run_flag": True
        })

        st.success("✅ Economics results saved to session state")

    # =========================
    # SENSITIVITY
    # =========================
    fig_sens = None
    if run_sensitivity:

        prices = np.linspace(oil_price * 0.5, oil_price * 1.5, 10)
        npvs = []

        for p in prices:

            rev = production_base * p * NRI * (1 - royalty)
            cost_tmp = production_base * opex * WI
            pre_tax = rev - cost_tmp
            tax_tmp = np.maximum(pre_tax, 0) * tax
            cf = pre_tax - tax_tmp

            for event in capex_schedule:
                idx = np.argmin(np.abs(t_base - event["year"]))
                cf[idx] -= event["value"]

            dcf_tmp = cf / ((1 + discount) ** np.maximum(t_mid_base, 0))
            npvs.append(np.sum(dcf_tmp))

        fig_sens = plot_price_sensitivity(
            prices,
            npvs,
            title=f"NPV Sensitivity ({time_mode})",
            time_mode=time_mode
        )
        st.plotly_chart(fig_sens)

    if fig_sens is not None:
        register_fig(
            key=f"economics_sensitivity_{time_mode}",
            fig=fig_sens,
            tags=["economics", "sensitivity", time_mode]
        )