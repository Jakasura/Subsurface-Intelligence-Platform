import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from .geomech_core import depth_to_meter

from utils.state_manager import get_masked_df, add_column, set_result, get_grouped_curve_options_geomech
from .geomech_core import *
from modules.geomechanics_new.helpers import detect_depth_column, detect_las_depth_unit
from .debug.debug_stress_pore_pressure import debug_stress_n_pore_pressure

# ==================================================
# Stress & Pore Pressure Tab
# ==================================================
def render_stress_pp():
    st.subheader("In-situ Stress & Pore Pressure")
    df = get_masked_df()
    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

    for col in ["Sv_MPa", "PorePressure_MPa", "Depth_m"]:
        if col not in df.columns:
            df[col] = np.nan
    # -------------------------
    # DEPTH
    # -------------------------
    if "DEPTH" in df.columns:
        depth_col = "DEPTH"
    else:
        depth_col = detect_depth_column(df)
    depth = df[depth_col].values.astype(float)
    depth_unit = st.selectbox("Depth Unit", ["m", "ft"])
    fluid = st.selectbox("Fluid Type", ["fresh", "seawater"])
    # ALWAYS use raw depth first
    depth = df[depth_col].astype(float).values

    # detect LAS unit sekali saja
    las_unit = detect_las_depth_unit(depth)

    # setelah depth_m dihitung
    depth_m = depth_to_meter(depth, depth_unit)

    df["Depth_m"] = depth_m
    df = df.sort_values("Depth_m").reset_index(drop=True)
    add_column("Depth_m", depth_m, source="geomechanics", overwrite=True)
    
    st.divider()

    # ==================================================
    # VERTICAL STRESS (Sv)
    # ==================================================
    st.subheader("Vertical Stress (Sv)")
    options, valid_columns = get_grouped_curve_options_geomech()
    rhob_col = st.selectbox(
        "Density Log (RHOB)",
        options,
        key="stress_rhob_col"
    )

    if rhob_col not in df.columns:
        st.error("Invalid RHOB selection (header detected)")
        return
        
    rhob_unit = st.selectbox(
        "RHOB Unit",
        ["g/cc", "kg/m3", "lb/ft3"],
        key="stress_rhob_unit"
    )


    st.divider()

    # ==================================================
    # PORE PRESSURE METHOD
    # ==================================================
    st.subheader("Pore Pressure Method")

    # ==================================================
    # NORMAL COMPACTION TREND (NCT)
    # ==================================================
    # st.subheader("Normal Compaction Trend (NCT)")

    with st.expander("Normal Compaction Trend (NCT)", expanded=False):
        nct_method = st.selectbox(
            "NCT Method",
            ["Exponential (Athy)", "Linear", "Envelope (RHOB)"]
        )

        if nct_method == "Exponential (Athy)":
            rho0 = st.number_input("RHOB shallow (kg/m3)", value=1900.0)
            rho_matrix = st.number_input("Matrix density (kg/m3)", value=2650.0)
            k_nct = st.number_input("Compaction coefficient k", value=5e-4, format="%.1e")

        elif nct_method == "Linear":
            rho0 = st.number_input("RHOB shallow (kg/m3)", value=1900.0)
            grad = st.number_input("Density gradient (kg/m3/m)", value=0.45)


    pp_method = st.selectbox(
        "Method",
        ["Eaton (Sonic)", "Eaton (Resistivity)", "Eaton (Density)", "Bowers", "Hybrid"]
    )

    # -------------------------
    # Eaton Sonic
    # -------------------------
    if pp_method in ["Eaton (Sonic)", "Hybrid"]:
        ratio_mode = st.selectbox(
            "Eaton Ratio Mode",
            ["dt/dtn (Standard)", "dtn/dt (Legacy)"],
            key="pp_ratio_mode"
        )
        dt_col = st.selectbox(
            "Sonic Log (DT)",
            options,
            key="pp_dt_col"
        )

        if dt_col not in df.columns:
            st.error("Invalid Sonic selection (header detected)")
            return
        dt_unit = st.selectbox(
            "DT Unit",
            ["µs/ft", "µs/m"],
            key="pp_dt_unit"
        )

        exp_sonic = st.slider(
            "Eaton Exponent (Sonic)",
            1.0, 5.0, 3.0,
            key="pp_exp_sonic"
        )

    # -------------------------
    # Eaton Resistivity
    # -------------------------
    if pp_method in ["Eaton (Resistivity)", "Hybrid"]:
        rt_col = st.selectbox(
            "Resistivity Log (RT)",
            options,
            key="pp_rt_col"
        )
        if rt_col not in df.columns:
            st.error("Invalid Resistivity selection (header detected)")
            return
        rt_normal = st.number_input(
            "Normal Compaction RT",
            value=2.0,
            key="pp_rt_normal"
        )

        exp_rt = st.slider(
            "Eaton Exponent (RT)",
            1.0, 5.0, 3.0,
            key="pp_exp_rt"
        )


    rhob_pp_col = None
    rhob_pp_unit = None
    # -------------------------
    # Eaton Density
    # -------------------------
    if pp_method in ["Eaton (Density)", "Hybrid"]:
        rhob_pp_col = st.selectbox(
            "Density Log for PP",
            options,
            key="pp_rhob_col"
        )
        if rhob_pp_col not in df.columns:
            st.error("Invalid Density for PP selection (header detected)")
            return
        rhob_pp_unit = st.selectbox(
            "RHOB Unit (PP)",
            ["g/cc", "kg/m3", "lb/ft3"],
            key="pp_rhob_unit"
        )

    # -------------------------
    # Bowers
    # -------------------------
    if pp_method in ["Bowers", "Hybrid"]:
        vp_col = st.selectbox(
            "Velocity / Sonic Log",
            options,
            key="pp_vp_col"
        )
        if vp_col not in df.columns:
            st.error("Invalid Sonic for PP selection (header detected)")
            return
        vp_unit = st.selectbox(
            "Velocity Unit",
            ["m/s", "ft/s", "dt_us_per_ft"],
            key="pp_vp_unit"
        )

        A = st.number_input("Bowers A", value=4.5)
        B = st.number_input("Bowers B", value=0.6)
        V0 = st.number_input("Vp0 (m/s)", value=1500.0)
    ph = hydrostatic_pressure(depth_m, "m", fluid=fluid)
    # ==================================================
    # CALCULATE
    # ==================================================
    if st.button("🌋 Calculate Stress & Pore Pressure"):

        # ---------- Sv ----------
        rhob_sv = rhob_to_kgm3(df[rhob_col].values, rhob_unit)

        sv = calculate_vertical_stress(
            rhob_sv, depth_m, "kg/m3", "m"
        )
        add_column("Sv_MPa", sv, source="geomechanics", overwrite=True)

        # ---------- NCT ----------
        if nct_method == "Exponential (Athy)":
            rhob_normal = calculate_rhob_normal(
                depth, depth_unit, rho0, rho_matrix, k_nct
            )
        elif nct_method == "Linear":
            rhob_normal = rhob_nct_linear(depth, depth_unit, rho0, grad)
        else:
            rhob_normal = rhob_nct_envelope(rhob_sv)

        dt_normal = calculate_dt_normal(depth, depth_unit)

        # ---------- PP ----------
        pp_curves = []

        if pp_method in ["Eaton (Sonic)", "Hybrid"]:
            dt = df[dt_col].astype(float).values
            if dt_unit == "µs/m":
                dt /= 0.3048
            dt = np.interp(depth_m, depth_m, dt)
            dt_normal = np.interp(depth_m, depth_m, dt_normal)
            pp_curves.append(
                calculate_pore_pressure_eaton_sonic(
                    sv, depth_m, dt, dt_normal, exp_sonic, "m", ratio_mode=ratio_mode
                )
            )

        if pp_method in ["Eaton (Resistivity)", "Hybrid"]:
            pp_curves.append(
                calculate_pore_pressure_eaton_resistivity(
                    sv, depth_m, df[rt_col].values, rt_normal, exp_rt, "m"
                )
            )

        if pp_method in ["Eaton (Density)", "Hybrid"] and rhob_pp_col is not None:

            rhob_pp = df[rhob_pp_col].astype(float).values

            if rhob_pp_unit == "g/cc":
                rhob_pp = rhob_pp * 1000
            elif rhob_pp_unit == "lb/ft3":
                rhob_pp = rhob_pp * 16.0185
            # else: already kg/m3

            if "Lithology" in df.columns:
                shale_mask = df["Lithology"].values == "Shale"
            else:
                shale_mask = None

            pp_den = calculate_pore_pressure_density(
                rhob=rhob_pp,
                rhob_normal=rhob_normal,
                depth=depth_m,
                sv=sv,
                rhob_unit="kg/m3",
                depth_unit= "m",
                shale_mask=shale_mask
            )

            pp_curves.append(pp_den)


        if pp_method in ["Bowers", "Hybrid"]:
            pp_curves.append(
                calculate_pore_pressure_bowers(
                    df[vp_col].values, sv, vp_unit, A, B, V0
                )
            )

        # pp_final = np.nanmean(pp_curves, axis=0)
        ph = hydrostatic_pressure(depth_m, "m", fluid=fluid)
        # pp_final = np.nanmedian(pp_curves, axis=0)

        weights = np.ones(len(pp_curves)) / len(pp_curves)
        pp_final = np.average(pp_curves, axis=0, weights=weights)

        # limit fisik
        pp_final = np.clip(pp_final, 0, sv)

        # apply hydrostatic as lower bound (optional, tapi hati2)
        pp_final = np.maximum(pp_final, ph)
        pp_final = np.minimum(pp_final, sv)

        st.write("=== DEBUG PP CURVES ===")
        for i, curve in enumerate(pp_curves):
            st.write(f"Curve {i}: min={np.nanmin(curve):.2f}, max={np.nanmax(curve):.2f}")

        st.write("Sv:", np.nanmin(sv), np.nanmax(sv))
        st.write("Ph:", np.nanmin(ph), np.nanmax(ph))
        
        st.write("CHECK FIX")
        st.write("Sv max:", np.nanmax(sv))
        st.write("Ph max:", np.nanmax(ph))

        st.write("Sv gradient approx:", np.nanmax(sv) / np.nanmax(depth_m))
        grad_sv = np.nanmax(sv) / np.nanmax(depth_m)
        st.write("Sv gradient:", grad_sv)
        st.write("Depth_m min/max:", np.nanmin(depth_m), np.nanmax(depth_m))
        st.write("RHOB RAW min/max:", np.nanmin(df[rhob_col]), np.nanmax(df[rhob_col]))
        st.write("RHOB SI min/max:", np.nanmin(rhob_sv), np.nanmax(rhob_sv))


        
        add_column("PorePressure_MPa", pp_final, source="geomechanics", overwrite=True)
        add_column("Depth_m", depth_m, source="geomechanics", overwrite=True)

        # ===============================
        # HORIZONTAL STRESS CALCULATION
        # ===============================
        if "Poisson_Ratio" in df.columns:
            nu = df["Poisson_Ratio"].astype(float).values
        else:
            st.warning("Poisson_Ratio not found → using default 0.25")
            nu = np.full(len(df), 0.25)

        nu = np.clip(nu, 0.15, 0.35)

        # Shmin_MPa = horizontal_stress(
        #     df["Sv_MPa"],
        #     df["PorePressure_MPa"],
        #     nu
        # )
        
        Shmin_MPa = horizontal_stress(
            df["Sv_MPa"].values,
            df["PorePressure_MPa"].values,
            nu
        )

        add_column("Shmin_MPa", Shmin_MPa, source="geomechanics", overwrite=True)
        # ===============================
        # ZOBACK SHMAX (CONSISTENT)
        # ===============================
        mu = 0.6
        R = ((1 + mu**2)**0.5 + mu)**2

        # Sv_eff = df["Sv_MPa"] - df["PorePressure_MPa"]

        Sv_eff = (df["Sv_MPa"].values - df["PorePressure_MPa"].values)
        Sv_eff = np.nan_to_num(Sv_eff, nan=0)

        Shmax_MPa = Sv_eff * R + df["PorePressure_MPa"]
        add_column("Shmax_MPa", Shmax_MPa, source="geomechanics", overwrite=True)

        st.success("Stress & Pore Pressure calculated successfully ✅")
        
        set_result("geomechanics", "stress_pp", {
            "Sv": sv,
            "Pp": pp_final
        })

        # ==================================================
        # PREVIEW TABLE – Stress & Pore Pressure
        # ==================================================
        df = get_masked_df()
        depth_plot = df["Depth_m"].values
        st.subheader("Preview – Stress & Pore Pressure & QC")
        n_rows = len(df)
        preview_sp = pd.DataFrame()

        # 2️⃣ Depth (m)
        preview_sp["Depth (m)"] = df["Depth_m"].values
        
        # 3️⃣ RHOB input & Sv
        if "stress_rhob_col" in st.session_state:
            rhob_col = st.session_state["stress_rhob_col"]
            rhob_unit = st.session_state.get("stress_rhob_unit", "kg/m3")
            rhob_sv = df[rhob_col].astype(float).values
            if rhob_unit == "g/cc":
                rhob_sv = rhob_sv
            preview_sp[f"RHOB ({rhob_unit})"] = rhob_sv

        if "Sv_MPa" in df.columns:
            preview_sp["Sv (MPa)"] = df["Sv_MPa"].values

        # 4️⃣ RHOB Normal (kg/m3)
        if "rhob_normal" in st.session_state:
            preview_sp["RHOB Normal (kg/m3)"] = st.session_state["rhob_normal"]

        # 5️⃣ Pore Pressure per metode
        if "PorePressure_MPa" in df.columns:
            pp_cols_added = []

            # Eaton Sonic
            if pp_method in ["Eaton (Sonic)", "Hybrid"] and "pp_dt_col" in st.session_state:
                dt_col = st.session_state["pp_dt_col"]
                dt_unit = st.session_state.get("pp_dt_unit", "µs/ft")
                dt_pp = df[dt_col].astype(float).values
                if dt_unit == "µs/m":
                    dt_pp /= 0.3048
                pp_sonic = calculate_pore_pressure_eaton_sonic(
                    df["Sv_MPa"].values, df["Depth_m"].values, dt_pp,
                    st.session_state.get("dt_normal", dt_pp),  # fallback aman
                    st.session_state.get("pp_exp_sonic", 3.0), "m"
                )
                preview_sp["PP Eaton Sonic (MPa)"] = pp_sonic
                pp_cols_added.append("PP Eaton Sonic (MPa)")

            # Eaton Resistivity
            if pp_method in ["Eaton (Resistivity)", "Hybrid"] and "pp_rt_col" in st.session_state:
                rt_col = st.session_state["pp_rt_col"]
                pp_res = calculate_pore_pressure_eaton_resistivity(
                    df["Sv_MPa"].values, df["Depth_m"].values,
                    df[rt_col].values,
                    st.session_state.get("pp_rt_normal", 2.0),
                    st.session_state.get("pp_exp_rt", 3.0),
                    "m"
                )
                preview_sp["PP Eaton Resistivity (MPa)"] = pp_res
                pp_cols_added.append("PP Eaton Resistivity (MPa)")

            # Eaton Density
            if pp_method in ["Eaton (Density)", "Hybrid"] and "pp_rhob_col" in st.session_state:
                rhob_pp_col = st.session_state["pp_rhob_col"]
                rhob_pp_unit = st.session_state.get("pp_rhob_unit", "kg/m3")
                rhob_pp = df[rhob_pp_col].astype(float).values
                if rhob_pp_unit == "g/cc":
                    rhob_pp *= 1000
                elif rhob_pp_unit == "lb/ft3":
                    rhob_pp *= 16.0185
                pp_den = calculate_pore_pressure_density(
                    rhob=rhob_pp,
                    rhob_normal=st.session_state.get("rhob_normal", rhob_pp),
                    depth=df["Depth_m"].values,
                    sv=df["Sv_MPa"].values,
                    rhob_unit="kg/m3",
                    depth_unit="m"
                )
                preview_sp["PP Eaton Density (MPa)"] = pp_den
                pp_cols_added.append("PP Eaton Density (MPa)")

            # Bowers
            if pp_method in ["Bowers", "Hybrid"] and "pp_vp_col" in st.session_state:
                vp_col = st.session_state["pp_vp_col"]
                vp_unit = st.session_state.get("pp_vp_unit", "m/s")
                A = st.session_state.get("A", 4.5)
                B = st.session_state.get("B", 0.6)
                V0 = st.session_state.get("V0", 1500.0)
                pp_bowers = calculate_pore_pressure_bowers(
                    df[vp_col].values, df["Sv_MPa"].values, vp_unit, A, B, V0
                )
                preview_sp["PP Bowers (MPa)"] = pp_bowers
                pp_cols_added.append("PP Bowers (MPa)")

            # PP Final
            preview_sp["PP Final (MPa)"] = df["PorePressure_MPa"].values

        # Tampilkan tabel
        st.dataframe(preview_sp, use_container_width=True, height=420)

        st.write("SV unit check:", np.nanmin(sv), np.nanmax(sv))
        st.write("PH unit check:", np.nanmin(ph), np.nanmax(ph))
        st.write("Depth range:", np.nanmin(depth_m), np.nanmax(depth_m))

        st.write("SV USED IN QC:", np.nanmin(sv), np.nanmax(sv))
        st.write("SV IN DF:", np.nanmin(df["Sv_MPa"]), np.nanmax(df["Sv_MPa"]))

        print("NaN SV:", np.isnan(sv).sum())
        print("NaN PH:", np.isnan(ph).sum())

        print("SV shape:", sv.shape)
        print("PH shape:", ph.shape)

        print("SV finite:", np.isfinite(sv).all())
        print("PH finite:", np.isfinite(ph).all())

        viol_idx = np.where(ph >= sv)[0]

        print("Violation count:", len(viol_idx))
        print("Example violations:")
        print("PH:", ph[viol_idx[:5]])
        print("SV:", sv[viol_idx[:5]])
        print("Depth:", depth_m[viol_idx[:5]])

        print("SV last 10:", sv[-10:])
        print("PH last 10:", ph[-10:])
        print("SV gradient mean:", np.mean(np.gradient(sv, depth_m)))


        # =========================
        # DATA PREPARATION DONE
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

        # ==================================================
        # PLOT
        # ==================================================
        if {"Sv_MPa", "PorePressure_MPa", "Depth_m"}.issubset(df.columns):

            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=df["Sv_MPa"],
                y=df["Depth_m"],
                name="Sv",
                line=dict(color="red")
            ))

            fig.add_trace(go.Scatter(
                x=df["PorePressure_MPa"],
                y=df["Depth_m"],
                name="Pore Pressure",
                line=dict(color="blue")
            ))

            fig.update_yaxes(autorange="reversed", title="Depth (m)")
            fig.update_xaxes(title="Pressure (MPa)")
            fig.update_layout(height=600)

            st.plotly_chart(fig, use_container_width=True)