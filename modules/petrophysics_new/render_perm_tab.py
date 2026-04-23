from .debug.debug_permeability_tab import debug_permeability_tab
import streamlit as st
import pandas as pd
import modules.petrophysics_new.core_petrophysics as petro
from modules.petrophysics_new.helpers import _display_plot, _display_table_new

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_df,
    add_column,
    set_result,
    get_result,
    get_meta,
    get_grouped_curve_options,
)

def render_perm_tab():
    st.subheader("Permeability")

    df = get_df()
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

    col1, col2, col3 = st.columns([1, 2, 1])

    all_cols = df.columns.tolist()
    phi_cols = [c for c in options if c.upper().startswith("PHI")]
    sw_cols = [c for c in options if c.upper().startswith("SW")]
    t2_cols = [c for c in options if "T2" in c.upper()]

    poro_col = None
    sw_col = None
    t2_col = None

    # ===============================
    # INPUT
    # ===============================
    with col1:
        # suggest porosity-like columns (optional)
        phi_cols = [c for c in options if "PHI" in c.upper() or "POR" in c.upper()]

        default_idx = 0
        if phi_cols:
            default_idx = options.index(phi_cols[0]) if phi_cols[0] in options else 0

        poro_col = st.selectbox(
            "Porosity",
            options,
            index=default_idx,
            key="perm_phi",
            help="Select porosity curve (auto-detected if available)"
        )

        if perm_method not in ["SDR (NMR)", "Carman–Kozeny", "Lucia (Rock Fabric)"]:
            sw_col = st.selectbox("Water Saturation", options, key="perm_sw")

        # ADVANCED
        if perm_method == "Coates–Dumanoir":
            a = st.number_input("a coefficient", 1000.0)
            b = st.number_input("b exponent (porosity)", 4.0)
            c = st.number_input("c exponent (Sw)", 2.0)

        elif perm_method == "Wyllie–Rose":
            a = st.number_input("a coefficient", 250.0)
            b = st.number_input("b exponent (porosity)", 3.0)

        elif perm_method == "SDR (NMR)":
            t2_col = st.selectbox("T2", t2_cols)
            a = st.number_input("a coefficient", 4.0)
            m = st.number_input("m exponent (porosity)", 4.0)
            n = st.number_input("n exponent (T2)", 2.0)

        elif perm_method == "Morris–Biggs":
            a = st.number_input("a coefficient", 1000.0)
            b = st.number_input("b exponent", 3.0)

        elif perm_method == "Carman–Kozeny":
            grain_d = st.number_input("Grain Diameter", 0.2)
            C = st.number_input("Kozeny Constant", 5.0)

        elif perm_method == "Lucia (Rock Fabric)":
            rf = st.number_input("Rock Fabric Number", 2.0)

        # ===============================
        # CALC
        # ===============================
        if st.button("Calculate Permeability"):

            phi = df[poro_col]

            if perm_method == "Timur":
                perm = petro.calculate_permeability_timur(phi, df[sw_col])

            elif perm_method == "Coates":
                perm = petro.calculate_permeability_coates(phi, df[sw_col])

            elif perm_method == "Coates–Dumanoir":
                perm = petro.calculate_permeability_coates_dumanoir(phi, df[sw_col], a, b, c)

            elif perm_method == "Wyllie–Rose":
                perm = petro.calculate_permeability_wyllie_rose(phi, df[sw_col], a, b)

            elif perm_method == "SDR (NMR)":
                perm = petro.calculate_permeability_sdr(phi, df[t2_col], a, m, n)

            elif perm_method == "Morris–Biggs":
                perm = petro.calculate_permeability_morris_biggs(phi, df[sw_col], a, b)

            elif perm_method == "Carman–Kozeny":
                perm = petro.calculate_permeability_carman_kozeny(phi, grain_d, C)

            elif perm_method == "Lucia (Rock Fabric)":
                perm = petro.calculate_permeability_lucia(phi, rf)

            col_name = f"Perm_{perm_method.replace('–','').replace(' ','_')}"
            # =========================
            # SET UNIT
            # =========================
            actual_col = add_column(
                col_name,
                perm,
                source="petrophysics_permeability",
                overwrite=True,
                unit="mD"
            )
            # meta = get_meta("curve_unit_map") or {}
            # meta[actual_col.upper()] = "mD"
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
                perm=perm,
                phi=df[poro_col] if poro_col in df.columns else None,
                sw=df[sw_col] if sw_col in df.columns else None,
                t2=df[t2_col] if t2_col in df.columns else None,
            )

            st.success(f"✅ {actual_col} calculated")

    # ===============================
    # PLOT
    # ===============================
    with col2:
        st.subheader("📈 Log Display")

        df = get_df()
        last_perm = get_result("petrophysics", "last_perm", default={})

        if not last_perm:
            st.info("Calculate Permeability first.")
        else:
            perm_cols = [c for c in df.columns if c.startswith("Perm_")]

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

        df = get_df()
        perm_cols = [c for c in df.columns if c.startswith("Perm_")]

        last_perm = get_result("petrophysics", "last_perm", default={})

        if not last_perm:
            st.info("Calculate Permeability first.")
        else:
            perm_cols = [c for c in df.columns if c.startswith("Perm_")]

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