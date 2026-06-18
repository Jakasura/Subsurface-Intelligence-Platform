from .debug.debug_sw_tab import debug_sw_tab
import streamlit as st
import pandas as pd
import numpy as np
import modules.petrophysics_new.core_petrophysics as petro
from modules.petrophysics_new.helpers import _display_plot, _display_table_new

from modules.petrophysics_new.unit_handler import (
    normalize_unit,
    convert_resistivity,
    convert_porosity,
    convert_fraction,
    validate_resistivity_range,
    validate_porosity_range,
    validate_vsh_range,
    validate_sw_range,
)

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_masked_df,
    add_column,
    set_result,
    get_meta,
    get_grouped_curve_options,
)

def render_sw_tab():

    st.subheader("Water Saturation Calculation")

    # ===============================
    # GET DATA FROM STATE
    # ===============================
    df = get_masked_df()
    depth_col = get_meta("depth_column", "DEPT")

    if df.empty:
        st.warning("No data available.")
        return

    sw_method = st.selectbox(
        "Select SW Method:",
        ["Archie", "Simandoux", "Indonesian", "Dual Water", "Waxman–Smits"],
        key="sw_method",
    )

    col1, col2, col3 = st.columns([1,2,1])

    # ===============================
    # AVAILABLE CURVES (AUTO INCLUDE VSH & PHI)
    # ===============================
    all_cols = df.columns.tolist()

    options = get_grouped_curve_options()

    vsh_cols = [c for c in all_cols if c.startswith("VShale_")]

    curve_unit_map = get_meta("curve_unit_map", {})

    rt_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["RT", "ILD", "RES", "LLD"])
    ]

    phi_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["PHI", "PHI_", "NPHI", "PHIE"])
    ]

    vsh_candidates = [
        c for c in options
        if any(k in c.upper() for k in ["VSH", "VSHALE"])
    ]

    default_rt = rt_candidates[0] if rt_candidates else options[1]
    default_phi = phi_candidates[0] if phi_candidates else options[1]
    default_vsh = vsh_candidates[0] if vsh_candidates else options[1]

    a = m = n = None
    rsh = None
    rwb = None
    B = None
    Qv = None

    vsh_col = None
    vsh_unit = None
    vsh_std = None
    
    equation_map = {
        "Archie": "Archie",
        "Simandoux": "Simandoux",
        "Indonesian": "Indonesian",
        "Dual Water": "Dual Water",
        "Waxman–Smits": "Waxman-Smits",
    }

    # ===============================
    # INPUT PANEL
    # ===============================
    with col1:
        if "sw_calculated" not in st.session_state:
            st.session_state["sw_calculated"] = False

        rt_col = st.selectbox("Select Resistivity (Rt) Curve:", options, index=options.index(default_rt), key="sw_rt")

        default_rt_unit = normalize_unit(
            curve_unit_map.get(rt_col.upper(), "ohm.m")
        )

        rt_unit = st.selectbox(
            "Rt Unit",
            ["ohm.m", "ohm.ft"],
            index=0 if default_rt_unit == "ohm.m" else 1,
            key="rt_unit"
        )

        phi_col = st.selectbox(
            "Select Porosity Curve:",
            options,
            index=options.index(default_phi), 
            key="sw_phi",
        )

        default_phi_unit = normalize_unit(
            curve_unit_map.get(phi_col.upper(), "v/v")
        )

        phi_unit_options = ["v/v", "%", "pu", "fraction", "unitless"]

        phi_unit = st.selectbox(
            "Porosity Unit",
            phi_unit_options,
            index=phi_unit_options.index(default_phi_unit)
            if default_phi_unit in phi_unit_options else 0,
            key="sw_phi_unit"
        )

        # ===============================
        # STANDARDIZED INPUTS
        # ===============================
        validate_resistivity_range(
            df[rt_col].values,
            rt_unit,
            curve_name=rt_col
        )

        validate_porosity_range(
            df[phi_col].values,
            phi_unit,
            curve_name=phi_col
        )

        rt_std = convert_resistivity(
            df[rt_col].values,
            rt_unit,
            "ohm.m"
        )

        phi_std = convert_porosity(
            df[phi_col].values,
            phi_unit,
            "v/v"
        )

        phi_std = np.asarray(phi_std, dtype=float)

        phi_max = np.nanmax(phi_std)

        if phi_max > 1.0 and phi_unit in ["pu", "%"]:

            st.warning(
                f"⚠️ Porosity appears unscaled "
                f"(max={phi_max:.2f}). "
                f"Auto converting to fraction."
            )

            phi_std = phi_std / 100.0

        # =========================================
        # POROSITY UNIT SANITY CHECK
        # =========================================
        try:
            phi_preview = pd.to_numeric(df[phi_col], errors="coerce")

            if phi_unit in ["%", "pu"]:

                # kalau ternyata data max cuma 0.3 / 0.4 / 1.0
                # berarti kemungkinan sebenarnya fractional
                if np.nanmax(phi_preview) <= 1.5:
                    st.warning(
                        "⚠️ Porosity values look fractional but selected unit is %/pu."
                    )

            elif phi_unit in ["v/v", "fraction", "unitless"]:

                # kalau data max 20-30
                # kemungkinan sebenarnya persen
                if np.nanmax(phi_preview) > 1.5:
                    st.warning(
                        "⚠️ Porosity values look percentage-like but selected unit is v/v."
                    )

        except Exception:
            pass

        rw = st.number_input("Formation Water Resistivity (Rw, ohm·m)", value=0.05, key="sw_rw")

        # ---------------- VSH ----------------
        if sw_method in ["Simandoux", "Indonesian", "Dual Water", "Waxman–Smits"]:
            if not vsh_cols:
                st.warning("No VShale available.")
                return

            vsh_col = st.selectbox("VShale:", options, index=options.index(default_vsh), key="sw_vsh")

            vsh_unit = normalize_unit(
                curve_unit_map.get(vsh_col.upper(), "v/v")
            )

        # ---------------- RSH ----------------
        if sw_method in ["Simandoux", "Indonesian"]:
            rsh = st.number_input("Rsh", value=5.0, key="sw_rsh")

        # ---------------- ARCHIE PARAM ----------------
        if sw_method in ["Archie", "Indonesian", "Dual Water", "Waxman–Smits"]:
            with st.expander("⚙️ Archie Parameters"):
                a = st.number_input("a – Tortuosity", value=1.0)
                m = st.number_input("m - Cementation", value=2.0)
                n = st.number_input("n – Saturation", value=2.0)

        if sw_method in ["Simandoux", "Indonesian", "Dual Water", "Waxman–Smits"]:
            validate_vsh_range(
                df[vsh_col].values,
                vsh_unit,
                curve_name=vsh_col
            )

            vsh_std = convert_fraction(
                df[vsh_col].values,
                vsh_unit,
                "v/v"
            )


        # ===============================
        # DUAL WATER
        # ===============================
        if sw_method == "Dual Water":

            with st.expander("🧪 Dual Water Parameters"):

                rwb = st.number_input("Rwb", value=0.05)

                qv_mode = st.radio("Qv Source", ["Auto", "Manual"])

                if qv_mode == "Manual":
                    Qv = st.number_input("Qv", value=0.2)
                else:
                    qv_method = st.selectbox("Qv Method", ["Juhasz", "Hill", "Fertl"])

                    if qv_method == "Juhasz":
                        Qv = petro.estimate_qv_juhasz(vsh_std)
                    elif qv_method == "Hill":
                        Qv = petro.estimate_qv_hill(vsh_std, phi_std)
                    else:
                        Qv = petro.estimate_qv_fertl(vsh_std)

                    # SAVE QV
                    add_column(f"Qv_{qv_method}", Qv, source="petrophysics_sw", overwrite=True, unit="meq/ml")

        # ===============================
        # WAXMAN–SMITS
        # ===============================
        if sw_method == "Waxman–Smits":

            with st.expander("🧪 Waxman–Smits Parameters"):

                B = st.number_input("B", value=4.5)

                qv_mode = st.radio("Qv Source", ["Auto", "Manual"], key="ws_qv")

                if qv_mode == "Manual":
                    Qv = st.number_input("Qv", value=0.2, key="ws_qv_val")
                else:
                    qv_method = st.selectbox("Qv Method", ["Juhasz", "Hill", "Fertl"], key="ws_qv_method")

                    if qv_method == "Juhasz":
                        Qv = petro.estimate_qv_juhasz(vsh_std)
                    elif qv_method == "Hill":
                        Qv = petro.estimate_qv_hill(vsh_std, phi_std)
                    else:
                        Qv = petro.estimate_qv_fertl(vsh_std)

                    add_column(f"Qv_{qv_method}", Qv, source="petrophysics_sw", overwrite=True, unit="meq/ml")



        # ===============================
        # WARNING QV
        # ===============================
        if sw_method in ["Dual Water", "Waxman–Smits"] and isinstance(Qv, (pd.Series)):
            if Qv.max() > 2:
                st.warning("⚠️ High Qv detected (>2)")

        sw_output_unit = st.selectbox(
            "SW Output Unit",
            ["v/v", "%"],
            key="sw_output_unit"
        )

        rt_std = np.where(rt_std <= 0, np.nan, rt_std)
        phi_std = np.where(phi_std <= 0, np.nan, phi_std)
        if vsh_std is not None:
            vsh_std = np.asarray(vsh_std, dtype=float)
            vsh_std = np.where((vsh_std < 0) | (vsh_std > 1.5), np.nan, vsh_std)

        # ===============================
        # CALCULATE
        # ===============================
        if st.button(f"Calculate {sw_method}"):

            if sw_method == "Archie":
                sw = petro.calculate_sw_archie(rt_std, rw, phi_std, a, m, n)

                sw = np.asarray(sw, dtype=float)
                sw = np.where(np.isfinite(sw), sw, np.nan)
                validate_sw_range(sw, normalize_unit("v/v"), "SW")

                sw_out = convert_fraction(sw, "v/v", sw_output_unit)

            elif sw_method == "Simandoux":
                sw = petro.calculate_sw_simandoux(rt_std, rw, phi_std, vsh_std, rsh)

                sw = np.asarray(sw, dtype=float)
                sw = np.where(np.isfinite(sw), sw, np.nan)
                validate_sw_range(sw, normalize_unit("v/v"), "SW")

                sw_out = convert_fraction(sw, "v/v", sw_output_unit)

            elif sw_method == "Indonesian":
                sw = petro.calculate_sw_indonesia(rt_std, rw, phi_std, vsh_std, rsh, a, m, n)

                sw = np.asarray(sw, dtype=float)
                sw = np.where(np.isfinite(sw), sw, np.nan)
                validate_sw_range(sw, normalize_unit("v/v"), "SW")

                sw_out = convert_fraction(sw, "v/v", sw_output_unit)

            elif sw_method == "Dual Water":
                sw = petro.calculate_sw_dual_water(
                    rt_std, rw, phi_std, vsh_std, rwb, Qv, a, m, n
                )

                sw = np.asarray(sw, dtype=float)
                sw = np.where(np.isfinite(sw), sw, np.nan)
                validate_sw_range(sw, normalize_unit("v/v"), "SW")

                sw_out = convert_fraction(sw, "v/v", sw_output_unit)

            elif sw_method == "Waxman–Smits":
                sw = petro.calculate_sw_waxman_smits(
                    rt_std, rw, phi_std, vsh_std, Qv, B, a, m, n
                )

                sw = np.asarray(sw, dtype=float)
                sw = np.where(np.isfinite(sw), sw, np.nan)
                validate_sw_range(sw, normalize_unit("v/v"), "SW")

                sw_out = convert_fraction(sw, "v/v", sw_output_unit)


            col_name = f"Sw_{sw_method.replace('–','').replace(' ','_')}"
            finite = sw[np.isfinite(sw)]
            actual_col = add_column(
                col_name,
                sw_out,
                source="petrophysics_sw",
                overwrite=True,
                unit=sw_output_unit,
                metadata={

                    "curve_family": "SATURATION",
                    "curve_type": "SW",

                    "petrophysical_domain": "Reservoir Characterization",

                    "calculation_method": sw_method,

                    "equation": equation_map.get(sw_method),

                    "input_curves": {
                        "rt": rt_col,
                        "phi": phi_col,
                        "vsh": vsh_col if "vsh_col" in locals() else None,
                    },

                    "input_units": {
                        "rt_original": rt_unit,
                        "phi_original": phi_unit,
                        "vsh_original": vsh_unit if "vsh_unit" in locals() else None,
                    },

                    "internal_units": {
                        "rt": "ohm.m",
                        "phi": "v/v",
                        "vsh": "v/v",
                    },

                    "parameters": {
                        "rw": rw,
                        "rsh": rsh if "rsh" in locals() else None,
                        "a": a if "a" in locals() else None,
                        "m": m if "m" in locals() else None,
                        "n": n if "n" in locals() else None,
                        "rwb": rwb if "rwb" in locals() else None,
                        "B": B if "B" in locals() else None,
                    },

                    "output_unit": sw_output_unit,

                    "valid_range": [0, 1],

                    "generated_by": "petrophysics_sw",

                    "qc": {
                        "nan_count": int(np.isnan(sw).sum()),
                        "min": float(np.nanmin(finite)) if finite.size else None,
                        "max": float(np.nanmax(finite)) if finite.size else None,
                    }
                }
            )

            debug_sw_tab(
                depth_m=df[depth_col],
                sw=sw,
                rt=rt_std,
                phi=phi_std,
                vsh=df[vsh_col] if vsh_col and vsh_col in df.columns else None,
                rw=rw,
                method=sw_method
            )

            set_result("petrophysics", "last_sw", {
                "method": sw_method,
                "col": actual_col
            })
            st.session_state["sw_calculated"] = True
            st.success(f"✅ {actual_col} calculated!")

    # ===============================
    # RELOAD DF (IMPORTANT)
    # ===============================
    df = get_masked_df()

    # ===============================
    # PLOT
    # ===============================
    with col2:
        st.subheader("📈 Log Display")

        sw_cols = [c for c in df.columns if c.startswith("Sw_")]

        if sw_cols:
            _display_plot(
                df,
                {
                    "Resistivity": [rt_col],
                    "Water Saturation": sw_cols
                },
                title="Water Saturation Analysis"
            )
        else:
            st.info("Calculate Water Saturation first.")
    # ===============================
    # TABLE
    # ===============================
    with col3:
        st.subheader("📊 Table Preview")

        if not st.session_state["sw_calculated"]:
            st.info("Calculate Water Saturation first.")
        else:
            sw_cols = [c for c in df.columns if c.startswith("Sw_")]

            display_cols = [depth_col, rt_col, phi_col]

            if sw_method in ["Simandoux", "Indonesian", "Dual Water", "Waxman–Smits"]:
                display_cols.append(vsh_col)

            display_cols += sw_cols
            display_cols = list(dict.fromkeys(display_cols))

            _display_table_new(df, display_cols)