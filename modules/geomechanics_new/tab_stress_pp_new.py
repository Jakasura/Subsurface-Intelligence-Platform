import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .geomech_core import depth_to_meter, hydrostatic_pressure, rhob_to_kgm3
from utils.state_manager import (
    get_masked_df,
    add_column,
    set_result,
    get_grouped_curve_options_geomech
)
from modules.geomechanics_new.helpers import (
    detect_depth_column,
    detect_las_depth_unit
)
from .geomech_core import *
from .debug.debug_stress_pore_pressure import debug_stress_n_pore_pressure


# ==================================================
# STRESS & PORE PRESSURE TAB (CLEAN VERSION)
# ==================================================
def render_stress_pp():

    st.subheader("In-situ Stress & Pore Pressure")

    # =========================
    # LOAD DATA
    # =========================
    df = get_masked_df()
    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

    df = df.copy()

    # ensure required columns exist
    for col in ["Sv_MPa", "PorePressure_MPa", "Depth_m"]:
        if col not in df.columns:
            df[col] = np.nan

    # =========================
    # DEPTH HANDLING (FIXED)
    # =========================
    depth_col = "DEPTH" if "DEPTH" in df.columns else detect_depth_column(df)

    depth_raw = df[depth_col].astype(float).values

    depth_unit = st.selectbox("Depth Unit", ["m", "ft"], key="depth_unit")
    fluid = st.selectbox("Fluid Type", ["fresh", "seawater"], key="fluid_type")

    depth_m = depth_to_meter(depth_raw, depth_unit)

    df["Depth_m"] = depth_m
    df = df.sort_values("Depth_m").reset_index(drop=True)

    # add_column("Depth_m", depth_m, source="geomechanics", overwrite=True)

    st.divider()

    # =========================
    # SV SECTION
    # =========================
    st.subheader("Vertical Stress (Sv)")

    options, _ = get_grouped_curve_options_geomech()

    rhob_col = st.selectbox(
        "Density Log (RHOB)",
        options,
        key="stress_rhob_col"
    )

    if rhob_col not in df.columns:
        st.error("Invalid RHOB selection")
        return

    rhob_unit = st.selectbox(
        "RHOB Unit",
        ["g/cc", "kg/m3", "lb/ft3"],
        key="stress_rhob_unit"
    )

    st.divider()

    # =========================
    # NCT
    # =========================
    st.subheader("Pore Pressure Method")

    with st.expander("Normal Compaction Trend (NCT)", expanded=False):

        nct_method = st.selectbox(
            "NCT Method",
            ["Exponential (Athy)", "Linear", "Envelope (RHOB)"],
            key="nct_method"
        )

        if nct_method == "Exponential (Athy)":
            rho0 = st.number_input("RHOB shallow (kg/m3)", value=1900.0)
            rho_matrix = st.number_input("Matrix density (kg/m3)", value=2650.0)
            k_nct = st.number_input("Compaction coefficient k", value=5e-4, format="%.1e")

        elif nct_method == "Linear":
            rho0 = st.number_input("RHOB shallow (kg/m3)", value=1900.0)
            grad = st.number_input("Density gradient (kg/m3/m)", value=0.45)

    # =========================
    # PP METHOD
    # =========================
    pp_method = st.selectbox(
        "Method",
        ["Eaton (Sonic)", "Eaton (Resistivity)", "Eaton (Density)", "Bowers", "Hybrid"],
        key="pp_method"
    )

    # ---- Sonic
    if pp_method in ["Eaton (Sonic)", "Hybrid"]:
        ratio_mode = st.selectbox(
            "Eaton Ratio Mode",
            ["dt/dtn (Standard)", "dtn/dt (Legacy)"],
            key="pp_ratio_mode"
        )

        dt_col = st.selectbox("Sonic Log (DT)", options, key="pp_dt_col")

        if dt_col not in df.columns:
            st.error("Invalid DT log")
            return

        dt_unit = st.selectbox("DT Unit", ["µs/ft", "µs/m"], key="pp_dt_unit")

        exp_sonic = st.slider("Eaton Exponent (Sonic)", 1.0, 5.0, 3.0, key="pp_exp_sonic")

    # ---- Resistivity
    if pp_method in ["Eaton (Resistivity)", "Hybrid"]:
        rt_col = st.selectbox("Resistivity Log (RT)", options, key="pp_rt_col")

        if rt_col not in df.columns:
            st.error("Invalid RT log")
            return

        rt_normal = st.number_input("Normal Compaction RT", value=2.0, key="pp_rt_normal")
        exp_rt = st.slider("Eaton Exponent (RT)", 1.0, 5.0, 3.0, key="pp_exp_rt")

    # ---- Density PP
    rhob_pp_col = None
    rhob_pp_unit = None

    if pp_method in ["Eaton (Density)", "Hybrid"]:
        rhob_pp_col = st.selectbox("Density Log for PP", options, key="pp_rhob_col")

        if rhob_pp_col not in df.columns:
            st.error("Invalid RHOB PP log")
            return

        rhob_pp_unit = st.selectbox(
            "RHOB Unit (PP)",
            ["g/cc", "kg/m3", "lb/ft3"],
            key="pp_rhob_unit"
        )

    # ---- Bowers
    if pp_method in ["Bowers", "Hybrid"]:
        vp_col = st.selectbox("Velocity / Sonic Log", options, key="pp_vp_col")

        if vp_col not in df.columns:
            st.error("Invalid VP log")
            return

        vp_unit = st.selectbox("Velocity Unit", ["m/s", "ft/s", "dt_us_per_ft"], key="pp_vp_unit")

        A = st.number_input("Bowers A", value=4.5, key="bowers_A")
        B = st.number_input("Bowers B", value=0.6, key="bowers_B")
        V0 = st.number_input("Vp0 (m/s)", value=1500.0, key="bowers_V0")

    # =========================
    # CALCULATE BUTTON
    # =========================
    if st.button("🌋 Calculate Stress & Pore Pressure"):

        # ==================================================
        # CLEAN INPUTS FIRST (IMPORTANT FIX)
        # ==================================================
        rhob_sv = rhob_to_kgm3(df[rhob_col].values, rhob_unit)
        rhob_sv = np.where(np.isfinite(rhob_sv), rhob_sv, np.nan)

        # interpolate NaN BEFORE physics
        rhob_sv = pd.Series(rhob_sv).interpolate(limit_direction="both").values

        # =========================
        # SV
        # =========================
        sv = calculate_vertical_stress(rhob_sv, depth_m, "kg/m3", "m")
        add_column("Sv_MPa", sv, source="geomechanics", overwrite=True, unit="MPa")

        # =========================
        # NCT
        # =========================
        if nct_method == "Exponential (Athy)":
            rhob_normal = calculate_rhob_normal(depth_raw, depth_unit, rho0, rho_matrix, k_nct)
        elif nct_method == "Linear":
            rhob_normal = rhob_nct_linear(depth_raw, depth_unit, rho0, grad)
        else:
            rhob_normal = rhob_nct_envelope(rhob_sv)

        # =========================
        # PP CURVES
        # =========================
        pp_curves = []

        # ---- Eaton Sonic
        if pp_method in ["Eaton (Sonic)", "Hybrid"]:
            dt = df[dt_col].astype(float).values

            if dt_unit == "µs/m":
                dt = dt / 0.3048

            dt = np.interp(depth_m, depth_m, dt)
            dt_normal = np.interp(depth_m, depth_m, calculate_dt_normal(depth_raw, depth_unit))

            pp_curves.append(
                calculate_pore_pressure_eaton_sonic(
                    sv, depth_m, dt, dt_normal, exp_sonic, "m",
                    ratio_mode=ratio_mode
                )
            )

        # ---- Eaton Resistivity
        if pp_method in ["Eaton (Resistivity)", "Hybrid"]:
            pp_curves.append(
                calculate_pore_pressure_eaton_resistivity(
                    sv, depth_m, df[rt_col].values, rt_normal, exp_rt, "m"
                )
            )

        # ---- Density PP
        if pp_method in ["Eaton (Density)", "Hybrid"] and rhob_pp_col:
            rhob_pp = df[rhob_pp_col].astype(float).values

            if rhob_pp_unit == "g/cc":
                rhob_pp *= 1000
            elif rhob_pp_unit == "lb/ft3":
                rhob_pp *= 16.0185

            pp_curves.append(
                calculate_pore_pressure_density(
                    rhob=rhob_pp,
                    rhob_normal=rhob_normal,
                    depth=depth_m,
                    sv=sv,
                    rhob_unit="kg/m3",
                    depth_unit="m"
                )
            )

        # ---- Bowers
        if pp_method in ["Bowers", "Hybrid"]:
            pp_curves.append(
                calculate_pore_pressure_bowers(
                    df[vp_col].values, sv, vp_unit, A, B, V0
                )
            )

        # =========================
        # PP FINAL (SAFE AVERAGING)
        # =========================
        pp_stack = np.vstack(pp_curves)

        weights = np.ones(len(pp_curves)) / len(pp_curves)
        pp_final = np.nanmean(pp_stack, axis=0)

        # physics constraints (SAFE)
        ph = hydrostatic_pressure(depth_m, "m", fluid=fluid)

        pp_final = np.clip(pp_final, ph * 0.8, sv * 0.98)

        add_column("PorePressure_MPa", pp_final, source="geomechanics", overwrite=True, unit="MPa")

        # =========================
        # HORIZONTAL STRESS
        # =========================
        nu = df["Poisson_Ratio"].values if "Poisson_Ratio" in df.columns else np.full(len(df), 0.25)
        nu = np.clip(nu, 0.15, 0.35)

        Shmin_MPa = horizontal_stress(sv, pp_final, nu)
        add_column("Shmin_MPa", Shmin_MPa, source="geomechanics", overwrite=True, unit="MPa")

        # Zoback Shmax
        mu = 0.6
        R = ((1 + mu**2)**0.5 + mu)**2

        Sv_eff = sv - pp_final
        Shmax_MPa = Sv_eff * R + pp_final

        add_column("Shmax_MPa", Shmax_MPa, source="geomechanics", overwrite=True, unit="MPa")

        # =========================
        # SESSION RESULT (SAFE)
        # =========================
        set_result("geomechanics", "stress_pp", {
            "Sv": sv,
            "Pp": pp_final
        })

        set_result("geomechanics", "stress_units", {
            "Depth_m": "m",
            "Sv_MPa": "MPa",
            "PorePressure_MPa": "MPa",
            "Shmin_MPa": "MPa",
            "Shmax_MPa": "MPa",
            "Rhob": "kg/m3"
        })

        # =========================
        # DEBUG
        # =========================
        qc_result = debug_stress_n_pore_pressure(
            depth_m=depth_m,
            sv=sv,
            ph=ph,
            pp=pp_final,
            rhob=rhob_sv,
            dz_expected=0.5,
            name="STRESS_PP_TAB"
        )

        # =========================
        # PREVIEW
        # =========================
        preview_sp = pd.DataFrame({
            "Depth (m)": depth_m,
            "Sv (MPa)": sv,
            "Pp (MPa)": pp_final,
            "Ph (MPa)": ph,
            "RHOB (kg/m3)": rhob_sv
        })

        st.dataframe(preview_sp, use_container_width=True, height=420)

        # =========================
        # PLOT
        # =========================
        fig = go.Figure()

        fig.add_trace(go.Scatter(x=sv, y=depth_m, name="Sv", line=dict(color="red")))
        fig.add_trace(go.Scatter(x=pp_final, y=depth_m, name="Pore Pressure", line=dict(color="blue")))

        fig.update_yaxes(autorange="reversed", title="Depth (m)")
        fig.update_xaxes(title="Pressure (MPa)")
        fig.update_layout(height=600)

        st.plotly_chart(fig, use_container_width=True)