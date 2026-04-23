from .debug.debug_sw_tab import debug_sw_tab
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
    get_meta,
    get_grouped_curve_options,
)

def render_sw_tab():

    st.subheader("Water Saturation Calculation")

    # ===============================
    # GET DATA FROM STATE
    # ===============================
    df = get_df()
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
    phi_cols = [c for c in all_cols if c.startswith("PHI_")]

    # ===============================
    # INPUT PANEL
    # ===============================
    with col1:
        if "sw_calculated" not in st.session_state:
            st.session_state["sw_calculated"] = False
    
        rt_col = st.selectbox("Select Resistivity (Rt) Curve:", options, key="sw_rt")

        phi_col = st.selectbox(
            "Select Porosity Curve:",
            options,
            key="sw_phi",
        )

        rw = st.number_input("Formation Water Resistivity (Rw, ohm·m)", value=0.05, key="sw_rw")

        # ---------------- VSH ----------------
        if sw_method in ["Simandoux", "Indonesian", "Dual Water", "Waxman–Smits"]:
            if not vsh_cols:
                st.warning("No VShale available.")
                return

            vsh_col = st.selectbox("VShale:", options, key="sw_vsh")

        # ---------------- RSH ----------------
        if sw_method in ["Simandoux", "Indonesian"]:
            rsh = st.number_input("Rsh", value=5.0, key="sw_rsh")

        # ---------------- ARCHIE PARAM ----------------
        if sw_method in ["Archie", "Indonesian", "Dual Water", "Waxman–Smits"]:
            with st.expander("⚙️ Archie Parameters"):
                a = st.number_input("a – Tortuosity", value=1.0)
                m = st.number_input("m - Cementation", value=2.0)
                n = st.number_input("n – Saturation", value=2.0)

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
                        Qv = petro.estimate_qv_juhasz(df[vsh_col])
                    elif qv_method == "Hill":
                        Qv = petro.estimate_qv_hill(df[vsh_col], df[phi_col])
                    else:
                        Qv = petro.estimate_qv_fertl(df[vsh_col])

                    # SAVE QV
                    add_column(f"Qv_{qv_method}", Qv, source="petrophysics_sw", overwrite=True)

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
                        Qv = petro.estimate_qv_juhasz(df[vsh_col])
                    elif qv_method == "Hill":
                        Qv = petro.estimate_qv_hill(df[vsh_col], df[phi_col])
                    else:
                        Qv = petro.estimate_qv_fertl(df[vsh_col])

                    add_column(f"Qv_{qv_method}", Qv, source="petrophysics_sw", overwrite=True)

        # ===============================
        # WARNING QV
        # ===============================
        if sw_method in ["Dual Water", "Waxman–Smits"] and isinstance(Qv, (pd.Series)):
            if Qv.max() > 2:
                st.warning("⚠️ High Qv detected (>2)")

        # ===============================
        # CALCULATE
        # ===============================
        if st.button(f"Calculate {sw_method}"):

            if sw_method == "Archie":
                sw = petro.calculate_sw_archie(df[rt_col], rw, df[phi_col], a, m, n)

            elif sw_method == "Simandoux":
                sw = petro.calculate_sw_simandoux(df[rt_col], rw, df[phi_col], df[vsh_col], rsh)

            elif sw_method == "Indonesian":
                sw = petro.calculate_sw_indonesia(df[rt_col], rw, df[phi_col], df[vsh_col], rsh, a, m, n)

            elif sw_method == "Dual Water":
                sw = petro.calculate_sw_dual_water(
                    df[rt_col], rw, df[phi_col], df[vsh_col], rwb, Qv, a, m, n
                )

            elif sw_method == "Waxman–Smits":
                sw = petro.calculate_sw_waxman_smits(
                    df[rt_col], rw, df[phi_col], df[vsh_col], Qv, B, a, m, n
                )

            col_name = f"Sw_{sw_method.replace('–','').replace(' ','_')}"

            actual_col = add_column(
                col_name,
                sw,
                source="petrophysics_sw",
                overwrite=True,
                unit="unitless"
            )

            debug_sw_tab(
                depth_m=df[depth_col],
                sw=sw,
                rt=df[rt_col],
                phi=df[phi_col],
                vsh=df[vsh_col] if "vsh_col" in locals() else None,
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
    df = get_df()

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