import streamlit as st
import pandas as pd
import modules.petrophysics_new.core_petrophysics as petro
from modules.petrophysics_new.helpers import _display_plot, _display_table_new

from .debug.debug_vsh_tab import debug_vsh_tab

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_df,
    add_column,
    set_result,
    get_result,
    merge_df,
    get_meta,
    get_grouped_curve_options,
    build_col_name,
)


def render_vsh_tab():
    st.subheader("Shale Volume")

    # ===============================
    # GET DATA FROM STATE (FIX)
    # ===============================
    df = get_df()
    depth_col = get_meta("depth_column", "DEPT")
    options = get_grouped_curve_options()

    if df.empty:
        st.warning("No data available.")
        return

    # curve_list = get_curve_list()

    # ===============================
    # METHOD
    # ===============================
    vsh_method = st.selectbox(
        "Select Vshale Method",
        ["Linear", "Larionov (Tertiary)", "Larionov (Older Rocks)", "Clavier", "Steiber"],
        key="vsh_method",
    )

    col1, col2, col3 = st.columns([1, 2, 1])

    # ===============================
    # INPUT + CALCULATION
    # ===============================
    with col1:
        if "vsh_calculated" not in st.session_state:
            st.session_state["vsh_calculated"] = False
        gr_candidates = [c for c in options if "GR" in c.upper()]
        default_gr = gr_candidates[0] if gr_candidates else options[0]

        gr_col = st.selectbox(
            "Select Gamma Ray (GR) curve:",
            options,
            index=options.index(default_gr),
            key="gr_curve",
        )

        if gr_col:
            gr_series = pd.to_numeric(df[gr_col], errors="coerce")

            gr_min = st.number_input(
                "GR Clean (GR_min)",
                value=float(gr_series.quantile(0.05)) if gr_series.notna().any() else 0.0,
                format="%.2f",
                key="gr_min",
            )

            gr_max = st.number_input(
                "GR Shale (GR_max)",
                value=float(gr_series.quantile(0.95)) if gr_series.notna().any() else 150.0,
                format="%.2f",
                key="gr_max",
            )

            if st.button("Calculate Vshale", key="btn_vsh"):

                # ===============================
                # CALCULATION
                # ===============================
                if vsh_method == "Linear":
                    vsh = petro.calculate_vshale_linear(df[gr_col], gr_min, gr_max)
                elif vsh_method == "Larionov (Tertiary)":
                    vsh = petro.calculate_vshale_larionov_tertiary(df[gr_col], gr_min, gr_max)
                elif vsh_method == "Larionov (Older Rocks)":
                    vsh = petro.calculate_vshale_larionov_older(df[gr_col], gr_min, gr_max)
                elif vsh_method == "Clavier":
                    vsh = petro.calculate_vshale_clavier(df[gr_col], gr_min, gr_max)
                else:
                    vsh = petro.calculate_vshale_steiber(df[gr_col], gr_min, gr_max)

                # ===============================
                # SAVE TO STATE (FIXED)
                # ===============================
                col_name = build_col_name("VShale", vsh_method)

                actual_col = add_column(
                    col_name,
                    vsh,
                    source="petrophysics_vshale",
                    overwrite=True,  # overwrite per method saja
                    unit="v/v",
                )

                # ===============================
                # CACHE RESULT
                # ===============================
                set_result(
                    "petrophysics",
                    "last_vsh",
                    {
                        "gr_col": gr_col,
                        "result_col": actual_col,
                        "method": vsh_method,
                    },
                )
                st.session_state["actual_vsh_col"] = actual_col
                st.session_state["vsh_calculated"] = True
                st.success(f"✅ {actual_col} calculated!")

                if st.session_state.get("vsh_calculated", False):

                    df = get_df()

                    debug_vsh_tab(
                        df=df,
                        gr_col=gr_col,
                        vsh_col=st.session_state.get("actual_vsh_col"),
                        gr_min=gr_min,
                        gr_max=gr_max,
                        method=vsh_method,
                        depth_col=depth_col
                    )

    # ===============================
    # RELOAD DF (SETELAH CALC)
    # ===============================
    df = get_df()

    # ===============================
    # PLOT
    # ===============================
    with col2:
        st.subheader("📈 Log Display")

        if not st.session_state["vsh_calculated"]:
            st.info("Calculate Vshale first.")
        else:
            last_vsh = get_result("petrophysics", "last_vsh", default={})

            vsh_cols = [c for c in df.columns if c.startswith("VShale_")]
            gr_plot_col = last_vsh.get("gr_col")

            track_map = {"VShale": vsh_cols}

            if gr_plot_col in df.columns:
                track_map = {
                    "Gamma Ray": [gr_plot_col],
                    "VShale": vsh_cols,
                }

            _display_plot(df, track_map, title="Shale Volume Analysis")

    # ===============================
    # TABLE
    # ===============================
    with col3:
        st.subheader("📊 Table Preview")

        if not st.session_state["vsh_calculated"]:
            st.info("Calculate Vshale first.")
        else:
            last_vsh = get_result("petrophysics", "last_vsh", default={})

            vsh_cols = [c for c in df.columns if c.startswith("VShale_")]

            display_cols = [depth_col]

            if last_vsh.get("gr_col") in df.columns:
                display_cols.append(last_vsh["gr_col"])

            display_cols += vsh_cols
            display_cols = list(dict.fromkeys(display_cols))

            df_clean = df.loc[:, ~df.columns.duplicated()].copy()

            _display_table_new(df_clean, display_cols)