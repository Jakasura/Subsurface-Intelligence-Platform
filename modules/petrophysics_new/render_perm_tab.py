from .debug.debug_permeability_tab import debug_permeability_tab
import streamlit as st
import pandas as pd
import numpy as np
import modules.petrophysics_new.core_petrophysics as petro
from modules.petrophysics_new.helpers import _display_plot, _display_table_new

from modules.petrophysics_new.unit_handler import (
    normalize_unit,
    convert_porosity,
    convert_t2,
    convert_grain_size,
    validate_porosity_range,
    validate_sw_range,
    validate_permeability_range,
)

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_masked_df,
    add_column,
    set_result,
    get_result,
    get_meta,
    get_grouped_curve_options,
)

def render_perm_tab():
    st.subheader("Permeability")

    df = get_masked_df()
    depth_col = get_meta("depth_column", "DEPT")

    options = get_grouped_curve_options()
    if df.empty:
        st.warning("No data available.")
        return

    perm_method = st.selectbox(
        "Select Permeability Method:",
        [
            "Timur",
            "Coates",
            "Coates–Dumanoir",
            "Wyllie–Rose",
            "SDR (NMR)",
            "Morris–Biggs",
            "Carman–Kozeny",
            "Lucia (Rock Fabric)",
        ],
        key="perm_method",
    )

    poro_col = None
    sw_col = None
    t2_col = None


    poro_candidates = [
        c for c in options
        if any(k in c.upper() for k in [
            "NPHI",
            "PHI",
            "PHIT",
            "PHIE",
            "POR"
        ])
    ]

    t2_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["T2"])
    ]

    sw_candidates = [
        c for c in options
        if any(k in c.upper() for k in [
            "SW",
            "SWT",
            "SW_",
            "BVW"
        ])
    ]

    default_poro = poro_candidates[0] if poro_candidates else options[1]
    default_t2 = t2_candidates[0] if t2_candidates else options[1]
    default_sw = sw_candidates[0] if sw_candidates else options[1]

    phi_std = None
    sw_std = None
    t2_std = None
    grain_std = None

    sw_unit = None
    t2_unit = None

    col1, col2, col3 = st.columns([1, 2, 1])
    # ===============================
    # INPUT
    # ===============================
    with col1:
        # suggest porosity-like columns (optional)

        poro_col = st.selectbox(
            "Porosity",
            options,
            index=options.index(default_poro),
            key="perm_phi",
            help="Select porosity curve (auto-detected if available)"
        )

        phi_unit = st.selectbox(
            "Porosity Unit",
            ["v/v", "%"],
            key="perm_phi_unit"
        )

        if perm_method not in ["SDR (NMR)", "Carman–Kozeny", "Lucia (Rock Fabric)"]:
            sw_col = st.selectbox("Water Saturation", options, index=options.index(default_sw), key="perm_sw")
            sw_unit = st.selectbox(
                "Sw Unit",
                ["v/v", "%"],
                key="perm_sw_unit"
            )

            sw_std = convert_porosity(
                df[sw_col].values,
                sw_unit,
                "v/v"
            )

        # ADVANCED
        if perm_method == "Coates–Dumanoir":
            a = st.number_input("a coefficient", 1000.0)
            b = st.number_input("b exponent (porosity)", 4.0)
            c = st.number_input("c exponent (Sw)", 2.0)

        elif perm_method == "Wyllie–Rose":
            a = st.number_input("a coefficient", 250.0)
            b = st.number_input("b exponent (porosity)", 3.0)

        elif perm_method == "SDR (NMR)":
            t2_col = st.selectbox("T2", options, index=options.index(default_t2), key="perm_t2")

            t2_unit = st.selectbox(
                "T2 Unit",
                ["ms", "s"],
                key="perm_t2_unit"
            )

            t2_std = convert_t2(
                df[t2_col].values,
                t2_unit,
                "ms"
            )

            a = st.number_input("a coefficient", 4.0)
            m = st.number_input("m exponent (porosity)", 4.0)
            n = st.number_input("n exponent (T2)", 2.0)

        elif perm_method == "Morris–Biggs":
            a = st.number_input("a coefficient", 1000.0)
            b = st.number_input("b exponent", 3.0)

        elif perm_method == "Carman–Kozeny":
            grain_d = st.number_input("Grain Diameter", 0.2)

            grain_unit = st.selectbox(
                "Grain Size Unit",
                ["mm", "micron"],
                key="grain_unit"
            )

            grain_std = float(
                convert_grain_size(
                    grain_d,
                    grain_unit,
                    "mm"
                )
            )

            C = st.number_input("Kozeny Constant", 5.0)

        elif perm_method == "Lucia (Rock Fabric)":
            rf = st.number_input("Rock Fabric Number", 2.0)

        perm_output_unit = st.selectbox(
            "Output Unit",
            ["mD", "D"],
            key="perm_output_unit"
        )

        # ==================================
        # CONVERT POROSITY
        # ==================================

        phi_std = convert_porosity(
            df[poro_col].values,
            phi_unit,
            "v/v"
        )

        phi_std = np.where(
            np.isfinite(phi_std),
            phi_std,
            np.nan
        )

        validate_porosity_range(
            phi_std,
            "v/v",
            curve_name=poro_col
        )

        # ==================================
        # SANITIZE
        # ==================================
        if sw_col:

            sw_std = convert_porosity(
                df[sw_col].values,
                sw_unit,
                "v/v"
            )

            validate_sw_range(
                sw_std,
                "v/v",
                curve_name=sw_col
            )

            sw_std = np.where(
                np.isfinite(sw_std),
                sw_std,
                np.nan
            )

        if t2_col:

            t2_std = convert_t2(
                df[t2_col].values,
                t2_unit,
                "ms"
            )

            t2_std = np.where(
                np.isfinite(t2_std),
                t2_std,
                np.nan
            )

        # ===============================
        # CALC
        # ===============================
        if st.button("Calculate Permeability"):

            finite_phi = np.isfinite(phi_std).sum()

            if finite_phi == 0:
                st.error("No valid porosity values found.")
                return

            if perm_method in [
                "Timur",
                "Coates",
                "Coates–Dumanoir",
                "Wyllie–Rose",
                "Morris–Biggs",
            ]:
                if sw_std is None or np.isfinite(sw_std).sum() == 0:
                    st.error("Valid water saturation curve required.")
                    return

            if perm_method == "SDR (NMR)":
                if t2_std is None or np.isfinite(t2_std).sum() == 0:
                    st.error("Valid T2 curve required.")
                    return

            try:

                phi = phi_std

                if perm_method == "Timur":
                    perm = petro.calculate_permeability_timur(phi, sw_std)

                elif perm_method == "Coates":
                    perm = petro.calculate_permeability_coates(phi, sw_std)

                elif perm_method == "Coates–Dumanoir":
                    perm = petro.calculate_permeability_coates_dumanoir(phi, sw_std, a, b, c)

                elif perm_method == "Wyllie–Rose":
                    perm = petro.calculate_permeability_wyllie_rose(phi, sw_std, a, b)

                elif perm_method == "SDR (NMR)":
                    perm = petro.calculate_permeability_sdr(phi, t2_std, a, m, n)

                elif perm_method == "Morris–Biggs":
                    perm = petro.calculate_permeability_morris_biggs(phi, sw_std, a, b)

                elif perm_method == "Carman–Kozeny":
                    perm = petro.calculate_permeability_carman_kozeny(phi, grain_std, C)

                elif perm_method == "Lucia (Rock Fabric)":
                    perm = petro.calculate_permeability_lucia(phi, rf)

                perm = pd.to_numeric(
                    perm,
                    errors="coerce"
                )

                perm = np.where(
                    np.isfinite(perm),
                    perm,
                    np.nan
                )

                perm = np.clip(
                    perm,
                    0,
                    None
                )

                if perm_output_unit == "D":
                    perm_out = perm / 1000.0
                else:
                    perm_out = perm.copy()

                method_suffix = (
                    perm_method.upper()
                    .replace("–", "_")
                    .replace("-", "_")
                    .replace(" ", "_")
                    .replace("(", "")
                    .replace(")", "")
                )

                unit_suffix = perm_output_unit.upper()

                col_name = f"PERM_{method_suffix}_{unit_suffix}"

                validate_permeability_range(
                    perm_out,
                    perm_output_unit,
                    curve_name=col_name
                )

                finite_perm = perm_out[np.isfinite(perm_out)]

                qc_min = float(np.nanmin(finite_perm)) if len(finite_perm) else None
                qc_max = float(np.nanmax(finite_perm)) if len(finite_perm) else None

                # =========================
                # SET UNIT
                # =========================
                actual_col = add_column(
                    col_name,
                    perm_out,
                    source="petrophysics_permeability",
                    overwrite=True,
                    unit=perm_output_unit,
                    metadata={

                        "curve_family": "PERMEABILITY",

                        "curve_type": "PERM",

                        "petrophysical_domain":
                            "Reservoir Characterization",

                        "calculation_method":
                            perm_method,

                        "input_curves": {
                            "phi": poro_col,
                            "sw": sw_col,
                            "t2": t2_col,
                        },

                        "input_units": {
                            "phi_original": phi_unit,
                            "sw_original": sw_unit if sw_col else None,
                            "t2_original": t2_unit if t2_col else None,
                        },

                        "internal_units": {
                            "phi": "v/v",
                            "sw": "v/v",
                            "t2": "ms",
                            "perm": "mD",
                        },

                        "output_unit": perm_output_unit,

                        "qc": {
                            "nan_count": int(np.isnan(perm_out).sum()),
                            "min": qc_min,
                            "max": qc_max,
                        }
                    }
                )

                set_result("petrophysics", "last_perm", {
                    "method": perm_method,
                    "result_col": actual_col,
                    "poro_col": poro_col,
                    "sw_col": sw_col,
                    "t2_col": t2_col,
                })

                # =========================
                # DEBUG CALL (NEW)
                # =========================
                debug_permeability_tab(
                    depth_m=df[depth_col],
                    perm=perm_out,
                    phi=phi_std,
                    sw=sw_std if sw_col else None,
                    t2=t2_std if t2_col else None,
                )

                st.success(f"✅ {actual_col} calculated")

            except Exception as e:
                st.error(f"Permeability calculation failed:\n\n{e}")
                st.exception(e)
                return

    # ===============================
    # PLOT
    # ===============================
    with col2:
        st.subheader("📈 Log Display")

        df = get_masked_df()
        last_perm = get_result("petrophysics", "last_perm", default={})

        if not last_perm:
            st.info("Calculate Permeability first.")
        else:
            perm_cols = [
                c for c in df.columns
                if c.upper().startswith("PERM_")
            ]

            track_map = {"Permeability": perm_cols}

            poro_used = last_perm.get("poro_col")
            if poro_used and poro_used in df.columns:
                track_map = {"Porosity": [poro_used], "Permeability": perm_cols}

            _display_plot(df, track_map, title="Permeability Analysis")

    # ===============================
    # TABLE (FIX TOTAL)
    # ===============================
    with col3:
        st.subheader("📊 Table Preview")

        df = get_masked_df()
        perm_cols = [
            c for c in df.columns
            if c.upper().startswith("PERM_")
        ]

        last_perm = get_result("petrophysics", "last_perm", default={})

        if not last_perm:
            st.info("Calculate Permeability first.")
        else:
            perm_cols = [
                c for c in df.columns
                if c.upper().startswith("PERM_")
            ]

            display_cols = [depth_col]

            for c in [
                last_perm.get("poro_col"),
                last_perm.get("sw_col"),
                last_perm.get("t2_col")
            ]:
                if c is not None and c in df.columns:
                    display_cols.append(c)

            display_cols += perm_cols

            display_cols = list(dict.fromkeys(display_cols))

            _display_table_new(df, display_cols)