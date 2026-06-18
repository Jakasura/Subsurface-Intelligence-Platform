import streamlit as st
import pandas as pd
import numpy as np
import modules.petrophysics_new.core_petrophysics as petro
from modules.petrophysics_new.helpers import _display_plot, _display_table_new

from .debug.debug_vsh_tab import debug_vsh_tab
from modules.petrophysics_new.unit_handler import (
    normalize_unit,
    validate_vsh_range,
    validate_gr_range,
    convert_gr,
)
# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    add_column,
    get_masked_df,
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
    df = get_masked_df()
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

        curve_unit_map = get_meta("curve_unit_map", {})

        default_gr_unit = normalize_unit(
            curve_unit_map.get(gr_col.upper(), "API")
        )

        gr_unit_options = ["API", "gAPI"]

        gr_unit = st.selectbox(
            "GR Unit",
            gr_unit_options,
            index=(
                gr_unit_options.index(default_gr_unit)
                if default_gr_unit in gr_unit_options
                else 0
            ),
            key="gr_unit"
        )

        output_unit = st.selectbox(
            "Output Unit",
            ["v/v", "%"],
            key="vsh_output_unit"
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

        # ===============================
        # VALIDATE + STANDARDIZE INPUT
        # ===============================

        validate_gr_range(
            df[gr_col].values,
            gr_unit,
            curve_name=gr_col
        )

        gr_std = convert_gr(
            df[gr_col].values,
            gr_unit,
            "API"
        )

        # sanitize input
        gr_std = np.where(
            np.isfinite(gr_std),
            gr_std,
            np.nan
        )

        # ===============================
        # CALCULATE
        # ===============================

        if st.button("Calculate Vshale", key="btn_vsh"):

            # -------------------------------
            # INTERNAL CALCULATION (v/v)
            # -------------------------------

            if vsh_method == "Linear":
                vsh = petro.calculate_vshale_linear(
                    gr_std,
                    gr_min,
                    gr_max
                )

            elif vsh_method == "Larionov (Tertiary)":
                vsh = petro.calculate_vshale_larionov_tertiary(
                    gr_std,
                    gr_min,
                    gr_max
                )

            elif vsh_method == "Larionov (Older Rocks)":
                vsh = petro.calculate_vshale_larionov_older(
                    gr_std,
                    gr_min,
                    gr_max
                )

            elif vsh_method == "Clavier":
                vsh = petro.calculate_vshale_clavier(
                    gr_std,
                    gr_min,
                    gr_max
                )

            else:
                vsh = petro.calculate_vshale_steiber(
                    gr_std,
                    gr_min,
                    gr_max
                )

            # ===============================
            # SANITIZE
            # ===============================

            vsh = pd.to_numeric(vsh, errors="coerce")

            vsh = np.where(
                np.isfinite(vsh),
                vsh,
                np.nan
            )

            # clip realistic range
            vsh = np.clip(vsh, 0, 1)

            # ===============================
            # VALIDATE INTERNAL OUTPUT
            # ===============================

            validate_vsh_range(
                vsh,
                "v/v",
                curve_name="VSH"
            )

            # ===============================
            # OUTPUT CONVERSION
            # ===============================

            if output_unit == "%":
                vsh_out = vsh * 100.0
            else:
                vsh_out = vsh.copy()

            # ===============================
            # COLUMN NAME
            # ===============================
            # sanitize unit for column name
            unit_suffix = (
                "PCT"
                if output_unit == "%"
                else "VV"
            )

            method_suffix = (
                vsh_method
                .replace(" ", "_")
                .replace("(", "")
                .replace(")", "")
            )

            col_name = f"VShale_{method_suffix}_{unit_suffix}"

            # ===============================
            # SAVE
            # ===============================
            actual_col = add_column(
                col_name,
                vsh_out,
                source="petrophysics_vshale",
                overwrite=True,
                unit=output_unit,
                metadata={

                    "curve_family": "SHALE_VOLUME",

                    "curve_type": "VSH",

                    "petrophysical_domain":
                        "Reservoir Characterization",

                    "calculation_method":
                        vsh_method,

                    # -------------------------
                    # INPUTS
                    # -------------------------

                    "input_curves": {
                        "gr": gr_col,
                    },

                    "input_units": {
                        "gr_original": gr_unit,
                    },

                    # -------------------------
                    # INTERNAL STANDARD
                    # -------------------------

                    "internal_units": {
                        "gr": "API",
                        "vsh": "v/v",
                    },

                    # -------------------------
                    # PARAMETERS
                    # -------------------------

                    "parameters": {
                        "gr_min": float(gr_min),
                        "gr_max": float(gr_max),
                    },

                    # -------------------------
                    # OUTPUT
                    # -------------------------

                    "output_unit": output_unit,

                    "valid_range": (
                        [0, 100]
                        if output_unit == "%"
                        else [0, 1]
                    ),

                    # -------------------------
                    # QC
                    # -------------------------

                    "qc": {

                        "nan_count":
                            int(np.isnan(vsh_out).sum()),

                        "min":
                            float(np.nanmin(vsh_out)),

                        "max":
                            float(np.nanmax(vsh_out)),

                        "internal_min_vsh":
                            float(np.nanmin(vsh)),

                        "internal_max_vsh":
                            float(np.nanmax(vsh)),
                    },

                    "generated_by":
                        "petrophysics_vshale",
                }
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

                df = get_masked_df()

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
    df = get_masked_df()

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