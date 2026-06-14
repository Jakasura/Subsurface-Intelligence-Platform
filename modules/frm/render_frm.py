import streamlit as st
import pandas as pd
import numpy as np

from modules.frm.subtab_calc_ui import subtab_calc_ui
from modules.frm.subtab_calc import subtab_calc
from modules.frm.subtab_calc_display import (
    render_frm_qc,
    render_frm_result_preview,
    render_frm_display,
    render_frm_crossplot,
    render_frm_summary,
)

from modules.frm.subtab_advanced import render_avo_tab, render_facies_fluid_tab, render_multiwell_batch_tab, render_forward_modeling_tab
from modules.frm.subtab_analysis import Uncertainty_Estimation, Trend_Regional_Correlation, ML_Features
from utils.render_cards import render_cards

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    init_state,
    get_masked_df,
    get_raw_df,
    merge_df,
    set_result,
    get_result,
    set_df,
    clear_results
)

# ======================================
# FRM Main Render
# ======================================
def render_frm_tab(df):
    init_state()

    # 🔥 ALWAYS GET FROM STATE MANAGER
    active_df = get_masked_df()

    if active_df.empty:
        st.info("No dataframe available.")
        return pd.DataFrame()

    # -----------------------------
    # Main Subtabs
    # -----------------------------
    tab_calc, tab_display, tab_crossplot, tab_advanced, tab_analysis = st.tabs([
        "🧮 Curve Generation",
        "📈 Display",
        "🔵 Crossplot",
        "⚙️ Advanced Analysis",
        "📊 Analysis & Derived Properties"
    ])

    # ======================================
    # 🧮 Curve Generation
    # ======================================
    with tab_calc:
        ui_values = subtab_calc_ui(active_df)
        if ui_values is None:
            return active_df

        set_result("frm", "last_inputs", ui_values)

        # =========================
        # RESET
        # =========================
        if ui_values["reset_clicked"]:
            set_df(get_raw_df(), source="frm_reset", as_raw=False)
            clear_results("frm")

            set_result("frm", "generated_cols", [])

            # 🔥 ADD THIS
            set_result("frm", "debug_dict", {})
            st.session_state.pop("frm_debug", None)

            st.success("FRM reset to raw LAS data.")
            st.rerun()

        # =========================
        # RUN CALC
        # =========================
        if ui_values["run_clicked"]:
            try:
                updated_df, generated_cols = subtab_calc(

                    df=active_df.copy(),

                    vp_col=ui_values["vp_col"],
                    vs_col=ui_values["vs_col"],
                    rho_col=ui_values["rho_col"],

                    # =========================
                    # UNIT FROM UI (INI YANG HILANG)
                    # =========================
                    vp_input_type=ui_values["vp_input_type"],
                    vp_unit=ui_values["vp_unit"],

                    vs_input_type=ui_values["vs_input_type"],
                    vs_unit=ui_values["vs_unit"],

                    rho_unit=ui_values["rho_unit"],

                    phi_unit=ui_values["phi_unit"],
                    # =========================
                    selected_outputs=ui_values["selected_outputs"],
                    fillna_method=ui_values["fillna_method"],
                    overwrite_existing=ui_values["overwrite_existing"],

                    phi_col=ui_values.get("phi_col"),
                    mode=ui_values.get("mode","elastic"),
                )

                merge_df(
                    updated_df,
                    source="frm_rock_physics",
                    overwrite=ui_values["overwrite_existing"]
                )

                set_result("frm", "generated_cols", generated_cols)

                st.success("Generated Rock Physics Curves")

                # st.rerun()   # 🔥 INI KUNCI 1-CLICK

            except Exception as e:
                st.error(f"FRM calculation failed: {e}")

        # =========================
        # DISPLAY (SETELAH UPDATE)
        # =========================
        latest_df = get_masked_df()

        render_frm_qc(
            latest_df,
            vp_col=ui_values["vp_col"],
            vs_col=ui_values["vs_col"],
            rho_col=ui_values["rho_col"]
        )

        # ==================================================
        # 🚀 OVERLAP DEPTH QUALITY UI (NEW - NO CHANGE LOGIC)
        # ==================================================
        from utils.state_manager import get_result

        debug = get_result("frm", "debug_dict", {})

        overlap = debug.get("advanced_settings", {}).get("overlap_depth_window", {})
        overlap_frac = float(overlap.get("overlap_fraction") or 0)
        overlap_n = int(overlap.get("overlap_n_rows") or 0)

        # 🚨 (A) WARNING CARD
        warning_text = None

        if overlap_frac < 0.2:
            warning_text = "CRITICAL: VERY LOW LOG OVERLAP - RESULTS UNRELIABLE"
        elif overlap_frac < 0.4:
            warning_text = "POOR LOG COVERAGE - INTERPRET WITH CAUTION"

        # 📊 (B) CONFIDENCE ZONE
        if overlap_n < 2000:
            confidence = "LOW CONFIDENCE ZONE"
        else:
            confidence = "ACCEPTABLE CONFIDENCE"

        # 🧭 (C) CLASSIFICATION
        if overlap_frac > 0.7:
            depth_class = "EXCELLENT"
        elif overlap_frac > 0.4:
            depth_class = "GOOD"
        elif overlap_frac > 0.2:
            depth_class = "POOR"
        else:
            depth_class = "CRITICAL"

        # 🎴 (D) RENDER UI CARDS
        metrics = {
            "Overlap Fraction": f"{overlap_frac:.3f}",
            "Overlap Rows": f"{overlap_n:,}",
            "Depth Quality": depth_class,
            "Confidence": confidence,
        }

        if warning_text:
            metrics["Warning"] = warning_text

        if overlap_n == 0 and overlap_frac == 0:
            st.info("No overlap data yet. Run calculation first.")
            return

        render_cards(metrics, cols_per_row=2)

        render_frm_result_preview(ui_values)
        render_frm_summary(latest_df)

    # ======================================
    # 📈 Display
    # ======================================
    with tab_display:
        render_frm_display(get_masked_df())

    # ======================================
    # 🔵 Crossplot
    # ======================================
    with tab_crossplot:
        render_frm_crossplot(get_masked_df())

    # ======================================
    # ⚙️ ADVANCED
    # ======================================
    with tab_advanced:
        subsubtab_facies, subsubtab_avo, subsubtab_forward, subsubtab_batch = st.tabs([
            "Facies & Fluid Indicator",
            "AVO Analysis (Well-Based)",
            "Forward Modeling / Synthetic Seismic",
            "Multi-Well Batch"
        ])

        # =====================================
        # 1️⃣ FACIES
        # =====================================
        with subsubtab_facies:
            out_df = render_facies_fluid_tab(get_masked_df())

            if out_df is not None:
                merge_df(out_df, source="frm_facies", overwrite=True)

        # =====================================
        # 2️⃣ AVO
        # =====================================
        with subsubtab_avo:
            out_df = render_avo_tab(get_masked_df())

            if out_df is not None:
                merge_df(out_df, source="frm_avo", overwrite=True)

        # =====================================
        # 3️⃣ FORWARD MODELING
        # =====================================
        with subsubtab_forward:
            out_df = render_forward_modeling_tab(get_masked_df())

            if out_df is not None:
                merge_df(out_df, source="frm_forward", overwrite=True)
                
        # =====================================
        # 4️⃣ MULTIWELL
        # =====================================
        with subsubtab_batch:
            last_inputs = get_result("frm", "last_inputs", {})

            well_dfs = {"Well_1": get_masked_df().copy()}

            updated_wells = render_multiwell_batch_tab(
                well_dfs,
                vp_col=last_inputs.get("vp_col"),
                vs_col=last_inputs.get("vs_col"),
                rho_col=last_inputs.get("rho_col"),
                selected_outputs=last_inputs.get("selected_outputs", [])
            )

            if "Well_1" in updated_wells:
                merge_df(updated_wells["Well_1"], source="frm_batch", overwrite=True)

    # ======================================
    # 📊 ANALYSIS
    # ======================================
    with tab_analysis:
        if get_masked_df().empty:
            st.info("No dataframe available.")
        else:
            subsubtab_uncertainty, subsubtab_trend, subsubtab_ml = st.tabs([
                "Uncertainty Estimation",
                "Trend / Regional Correlation",
                "ML-ready Features"
            ])

            # -----------------------------
            # Uncertainty
            # -----------------------------
            with subsubtab_uncertainty:
                updated_df = Uncertainty_Estimation(get_masked_df(), prefix="analysis_uncertainty")

                if updated_df is not None:
                    merge_df(updated_df, source="frm_uncertainty", overwrite=True)

            # -----------------------------
            # Trend
            # -----------------------------
            with subsubtab_trend:
                updated_df = Trend_Regional_Correlation(get_masked_df(), prefix="analysis_trend")

                if updated_df is not None:
                    merge_df(updated_df, source="frm_trend", overwrite=True)

            # -----------------------------
            # ML Features
            # -----------------------------
            with subsubtab_ml:
                ml_df = ML_Features(get_masked_df(), prefix="analysis_ml")

                if ml_df is not None:
                    merge_df(ml_df, source="frm_ml", overwrite=True)

    return get_masked_df()