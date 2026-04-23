import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from utils.geomech_core import (
    calculate_vertical_stress,
    calculate_pore_pressure_eaton_resistivity,
    calculate_pore_pressure_eaton_sonic,
    calculate_pore_pressure_density,
    calculate_pore_pressure_bowers,
    calculate_dynamic_elastic,
    #estimate_ucs,
    hydrostatic_pressure,
    breakout_pressure,
    tensile_pressure,
    pressure_to_mud_weight_sg,
    render_stress_polygon,
    depth_to_meter,
    horizontal_stress,
    calculate_rhob_normal,
    calculate_dt_normal,

    # NCT
    rhob_nct_linear,
    rhob_nct_exponential,
    rhob_nct_envelope,
    
    #Convertion
    mpa_to_psi,
    m_to_ft,
    pressure_to_mudweight_ppg,
    fracture_mw_ppg,
    
    #UCS
    ucs_horsrud,
    ucs_mcnally,
    ucs_bradford,
)

from utils.state_manager import (
    get_df, merge_df, 
    add_column, 
    set_result, 
    get_result,
    require_las,
)
df = get_df()

# ======================================================
# OPTIONAL ML
# ======================================================
try:
    from sklearn.ensemble import RandomForestRegressor
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


# ======================================================
# ML HELPER
# ======================================================
def ml_predict(df, target, features):
    if not SKLEARN_AVAILABLE:
        return None, None, "scikit-learn not installed"

    if target not in df.columns:
        return None, None, f"Target '{target}' not found."

    missing_feat = [c for c in features if c not in df.columns]
    if missing_feat:
        return None, None, f"Missing logs: {', '.join(missing_feat)}"

    clean = df[features + [target]].dropna()

    if len(clean) < 50:
        return None, None, "Not enough clean data (<50 samples)"

    X = clean[features]
    y = clean[target]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=10,
        random_state=42
    )
    model.fit(X, y)

    return model.predict(df[features]), model, "OK"


# ======================================================
# MAIN RENDER (STATE SAFE)
# ======================================================
def render_geomechanics():

    # ---------- INIT STATE ----------
    if not require_las():
        st.error("No LAS data loaded")
        return

    df = get_df()

    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

    # =========================
    # PATCH: DEPTH HANDLING LAS
    # =========================
    depth = pd.to_numeric(pd.Index(df.index), errors="coerce").to_numpy(dtype=float)

    if depth.size == 0:
        st.error("Depth index is empty.")
        return

    if np.all(np.isnan(depth)):
        st.error("Depth index contains only NaN / invalid values.")
        return

    st.session_state["depth_raw"] = depth

    if "Depth_m" not in df.columns:
        df["Depth_m"] = depth_to_meter(depth, "m")
        merge_df(df)

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🧱 Rock Properties",
        "🌋 Stress & Pore Pressure",
        "🪟 Mud Window",
        "📐 Stress Polygon",
        "⚖️ Failure Analysis",
        "🧠 ML Prediction",
    ])

    # === PATCH: UNIT HANDLING FOR ROCK PROPERTIES (DT & RHOB) ===
    # Tujuan:
    # 1) UI eksplisit memilih unit RHOB & DT
    # 2) Konversi dilakukan SEBELUM dipakai oleh calculate_dynamic_elastic
    # 3) Semua fungsi core tetap konsisten (SI-based)

    # ==================================================
    # ROCK PROPERTIES (FULL + QC + LITHO)
    # ==================================================
    with tab1:
        st.subheader("Elastic & Rock Strength Properties")
        st.caption("⚠️ Empirical correlations – quick-look geomechanics (QC guarded)")

        # ------------------------------------------------
        # DEPTH dari LAS
        # ------------------------------------------------
        depth = df.index.values.astype(float)  # gunakan DEPT LAS langsung

        # ------------------------------------------------
        # LOG SELECTION
        # ------------------------------------------------
        col1, col2 = st.columns(2)

        with col1:
            rhob_col = st.selectbox(
                "Density Log (RHOB)",
                df.columns,
                key="rp_rhob_col"
            )
            rhob_unit = st.selectbox(
                "RHOB Unit (as in LAS)",
                ["g/cc", "kg/m3"],
                key="rp_rhob_unit"
            )

        with col2:
            dt_col = st.selectbox(
                "Sonic DT Log",
                df.columns,
                key="rp_dt_col"
            )
            dt_unit = st.selectbox(
                "DT Unit (as in LAS)",
                ["µs/ft", "µs/m"],
                key="rp_dt_unit"
            )
        st.divider()
        # ------------------------------------------------
        # ELASTIC OPTIONS
        # ------------------------------------------------
        st.markdown("### Elastic Modulus")
        elastic_type = st.radio(
            "Elastic Type",
            ["Dynamic (Sonic)", "Static (Converted from Dynamic)"],
            horizontal=True
        )

        static_method = "linear"
        if elastic_type == "Static (Converted from Dynamic)":
            static_method = st.selectbox(
                "Dynamic → Static Conversion",
                ["linear", "soft_rock", "stiff_rock"]
            )

        # ------------------------------------------------
        # UCS OPTIONS
        # ------------------------------------------------
        st.markdown("### UCS Correlation")
        ucs_method = st.selectbox(
            "UCS Model",
            ["Horsrud", "McNally", "Bradford"]
        )

        enable_guardrail = st.checkbox(
            "Enable QC Guardrail (Recommended)",
            value=True
        )

        # sebelum tombol "Calculate Rock Properties"
        young = np.full(len(df), np.nan)
        nu = np.full(len(df), np.nan)
        ucs = np.full(len(df), np.nan)
        vp = np.full(len(df), np.nan)
        vs = np.full(len(df), np.nan)
        rhob_input = np.full(len(df), np.nan)
        rhob_si = np.full(len(df), np.nan)
        dt_input = np.full(len(df), np.nan)
        dt_std = np.full(len(df), np.nan)
        young_qc = np.full(len(df), False)
        ucs_qc = np.full(len(df), False)
        litho = np.full(len(df), "Unknown", dtype=object)

        # ==================================================
        # CALCULATE ROCK PROPERTIES BUTTON
        # ==================================================
        if st.button("🧱 Calculate Rock Properties"):

            # ------------------------------------------------
            # RHOB HANDLING → kg/m3
            # ------------------------------------------------
            rhob_input = df[rhob_col].astype(float).values
            rhob_si = rhob_input * 1000.0 if rhob_unit == "g/cc" else rhob_input.copy()

            # ------------------------------------------------
            # DT HANDLING → µs/ft
            # ------------------------------------------------
            dt_input = df[dt_col].astype(float).values
            dt_std = dt_input / 0.3048 if dt_unit == "µs/m" else dt_input.copy()

            # ------------------------------------------------
            # DYNAMIC ELASTIC
            # ------------------------------------------------
            elastic = calculate_dynamic_elastic(
                dt_std,
                rhob_si,
                rhob_unit="kg/m3",
                guardrail=enable_guardrail
            )

            young_dyn = elastic["young_dyn_gpa"]
            nu = elastic["poisson"]
            vp = elastic["vp_m_s"]
            vs = elastic["vs_m_s"]
            young_qc = elastic["qc_flag"]

            # ------------------------------------------------
            # STATIC ELASTIC (Optional)
            # ------------------------------------------------
            if elastic_type == "Static (Converted from Dynamic)":
                young = dynamic_to_static_young(young_dyn, method=static_method)
            else:
                young = young_dyn.copy()

            # ------------------------------------------------
            # UCS
            # ------------------------------------------------
            if ucs_method == "Horsrud":
                ucs, ucs_qc = ucs_horsrud(young, guardrail=enable_guardrail)
            elif ucs_method == "McNally":
                ucs, ucs_qc = ucs_mcnally(dt_std, guardrail=enable_guardrail)
            else:
                ucs, ucs_qc = ucs_bradford(dt_std, guardrail=enable_guardrail)

            # ------------------------------------------------
            # AUTO LITHOLOGY
            # ------------------------------------------------
            litho = np.full(len(depth), "Unknown", dtype=object)
            litho[(dt_std > 160) & (rhob_si < 2300)] = "Shale"
            litho[(dt_std < 90) & (rhob_si > 2400)] = "Carbonate"
            litho[(dt_std < 120) & (rhob_si >= 2200) & (rhob_si <= 2400)] = "Sandstone"

            # ------------------------------------------------
            # STORE
            # ------------------------------------------------
            add_column("Young_GPa", young)
            add_column("Poisson_Ratio", nu)
            add_column("UCS_MPa", ucs)
            add_column("Lithology", litho)
            add_column("Vp", vp)
            add_column("Rhob", rhob_si)

            set_result("geomechanics", "rock_properties", {
                "young": young,
                "ucs": ucs,
                "poisson": nu,
                "lithology": litho
            })
            st.success("✅ Rock properties computed with QC-safe workflow")


            # ==================================================
            # PREVIEW TABLE
            # ==================================================
            st.subheader("Preview – Rock Properties & QC")

            preview = pd.DataFrame({
                "Depth (m)": depth,
                f"RHOB ({rhob_unit})": rhob_input,
                "RHOB (kg/m3)": rhob_si,
                f"DT ({dt_unit})": dt_input,
                "DT (µs/ft)": dt_std,
                "Vp (m/s)": vp,
                "Vs (m/s)": vs,
                "Young (GPa)": young,
                "Poisson": nu,
                "UCS (MPa)": ucs,
                "Elastic QC": young_qc,
                "UCS QC": ucs_qc,
                "Lithology": litho
            })

            st.dataframe(preview, use_container_width=True, height=420)

            # ==================================================
            # LOG PLOTS
            # ==================================================
            st.subheader("Depth Plots")

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=dt_std, y=depth, name="DT (µs/ft)"))
            fig.add_trace(go.Scatter(x=young, y=depth, name="Young (GPa)", xaxis="x2"))

            fig.update_layout(
                yaxis=dict(autorange="reversed", title="Depth (m)"),
                xaxis=dict(title="DT (µs/ft)"),
                xaxis2=dict(
                    title="Young (GPa)",
                    overlaying="x",
                    side="top"
                ),
                height=550
            )

            st.plotly_chart(fig, use_container_width=True)

            # ================================
            # LITHOLOGY CLASSIFICATION
            # ================================
            litho = np.full(len(dt_std), "Unknown", dtype=object)

            sand = (dt_std < 120) & (rhob_si >= 2200) & (rhob_si <= 2400)
            shale = (dt_std >= 120) & (rhob_si < 2600)
            carbonate = (dt_std < 90) & (rhob_si > 2600)

            litho[sand] = "Sandstone"
            litho[shale] = "Shale"
            litho[carbonate] = "Carbonate"

            # ================================
            # STYLE DICTIONARY
            # ================================
            litho_color = {
                "Sandstone": "goldenrod",
                "Shale": "slategray",
                "Carbonate": "royalblue",
                "Unknown": "lightgray"
            }
            
            litho_symbol = {
                "Sandstone": "circle",
                "Shale": "square",
                "Carbonate": "triangle-up",
                "Unknown": "x"
            }

            # ==================================================
            # LOG PLOTS UCS, Young, Lithology & Crossplot
            # ==================================================
            st.subheader("Rock Properties – Lithology, UCS, & Young")

            fig = go.Figure()


            # ======================================================
            # TRACK 0 — LITHOLOGY COLUMN
            # ======================================================
            for l in np.unique(litho):
                mask = litho == l
                fig.add_trace(go.Scatter(
                    x=np.ones(mask.sum()),
                    y=depth[mask],
                    mode="markers",
                    marker=dict(
                        size=14,
                        symbol=litho_symbol[l],
                        color=litho_color[l],
                        line=dict(width=0.5, color="black")
                    ),
                    name=f"Lithology – {l}",
                    xaxis="x",
                    yaxis="y"
                ))

            # ======================================================
            # TRACK 1 — UCS vs Depth
            # ======================================================
            fig.add_trace(go.Scatter(
                x=ucs,
                y=depth,
                mode="lines",
                line=dict(color="firebrick"),
                name="UCS (MPa)",
                xaxis="x2",
                yaxis="y"
            ))

            # QC flag UCS
            fig.add_trace(go.Scatter(
                x=ucs[ucs_qc],
                y=depth[ucs_qc],
                mode="markers",
                marker=dict(color="blue", size=6, symbol="x"),
                name="UCS QC",
                xaxis="x2",
                yaxis="y"
            ))

            # ======================================================
            # TRACK 2 — Young vs Depth
            # ======================================================
            fig.add_trace(go.Scatter(
                x=young,
                y=depth,
                mode="lines",
                line=dict(color="navy"),
                name="Young (GPa)",
                xaxis="x3",
                yaxis="y"
            ))

            # QC flag Young
            fig.add_trace(go.Scatter(
                x=young[young_qc],
                y=depth[young_qc],
                mode="markers",
                marker=dict(color="red", size=6, symbol="x"),
                name="Young QC",
                xaxis="x3",
                yaxis="y"
            ))

            # ======================================================
            # LAYOUT
            # ======================================================
            fig.update_layout(
                height=700,

                # ==================================================
                # SHARED DEPTH AXIS
                # ==================================================
                yaxis=dict(
                    title="Depth (m)",
                    autorange="reversed",
                    domain=[0, 1]
                ),

                # ==================================================
                # TRACK 0 — LITHOLOGY
                # ==================================================
                xaxis=dict(
                    title="Lithology",
                    domain=[0.0, 0.30],
                    showticklabels=False
                ),

                # ==================================================
                # TRACK 1 — UCS
                # ==================================================
                xaxis2=dict(
                    title="UCS (MPa)",
                    domain=[0.33, 0.65],
                    anchor="y"
                ),

                # ==================================================
                # TRACK 2 — YOUNG
                # ==================================================
                xaxis3=dict(
                    title="Young (GPa)",
                    domain=[0.67, 1],
                    anchor="y"
                )
            )
            
            st.plotly_chart(fig, use_container_width=True)


            # ==================================================
            # CROSSPLOTS – Rock Properties
            # ==================================================
            if "df_geomech" in st.session_state:
                df = st.session_state["df_geomech"].copy()

                # ===== Pastikan kolom yang tersedia =====
                required_cols = {
                    "Young_GPa": "Young (GPa)",
                    "UCS_MPa": "UCS (MPa)",
                    "Vp": "Vp (m/s)",
                    "Rhob": "Rhob (kg/m³)",
                    "Lithology": "Lithology",
                    "Depth_m": "Depth (m)"
                }

                # Ambil kolom yang benar-benar ada
                available_cols = {k: v for k, v in required_cols.items() if k in df.columns}

                if "Young_GPa" in available_cols and "UCS_MPa" in available_cols:
                    st.subheader("Rock Properties Crossplots")

                    col1, col2 = st.columns(2)

                    # ===============================
                    # 1️⃣ Young vs UCS (Mechanical)
                    # ===============================
                    with col1:
                        # Warna berdasarkan lithology jika ada
                        if "Lithology" in available_cols:
                            litho_color = {
                                "Sandstone": "goldenrod",
                                "Shale": "slategray",
                                "Carbonate": "royalblue",
                                "Unknown": "lightgray"
                            }
                            colors = df["Lithology"].map(litho_color)
                        else:
                            colors = "steelblue"

                        fig1 = go.Figure()
                        fig1.add_trace(go.Scatter(
                            x=df["Young_GPa"],
                            y=df["UCS_MPa"],
                            mode="markers",
                            marker=dict(size=7, color=colors),
                            text=df["Depth_m"] if "Depth_m" in available_cols else None,
                            hovertemplate=(
                                ("Depth: %{text:.1f} m<br>" if "Depth_m" in available_cols else "") +
                                "Young: %{x:.2f} GPa<br>"
                                "UCS: %{y:.2f} MPa<br>"
                                "<extra></extra>"
                            )
                        ))

                        fig1.update_layout(
                            title="Young (GPa) vs UCS (MPa)",
                            xaxis_title="Young (GPa)",
                            yaxis_title="UCS (MPa)",
                            template="plotly_white",
                            height=500
                        )

                        st.plotly_chart(fig1, use_container_width=True)

                    # ===============================
                    # 2️⃣ Vp vs Rhob (Geophysical / NCT)
                    # ===============================
                    with col2:
                        if "Vp" in df.columns and "Rhob" in df.columns:
                            fig2 = go.Figure()
                            unique_lithos = df["Lithology"].unique()
                            litho_color = {
                                "Sandstone": "goldenrod",
                                "Shale": "slategray",
                                "Carbonate": "royalblue",
                                "Unknown": "lightgray"
                            }

                            for lith in unique_lithos:
                                mask = df["Lithology"] == lith
                                fig2.add_trace(go.Scatter(
                                    x=df.loc[mask, "Vp"],
                                    y=df.loc[mask, "Rhob"],
                                    mode="markers",
                                    marker=dict(size=7, color=litho_color.get(lith, "lightgray")),
                                    name=lith,
                                    text=df.loc[mask, "Depth_m"] if "Depth_m" in df.columns else None,
                                    hovertemplate=(
                                        ("Depth: %{text:.1f} m<br>" if "Depth_m" in df.columns else "") +
                                        "Vp: %{x:.0f} m/s<br>"
                                        "Rhob: %{y:.0f} kg/m³<br>"
                                        "<extra></extra>"
                                    )
                                ))

                            fig2.update_layout(
                                title="Vp vs Rhob",
                                xaxis_title="Vp (m/s)",
                                yaxis_title="Rhob (kg/m³)",
                                template="plotly_white",
                                height=500
                            )
                            st.plotly_chart(fig2, use_container_width=True)
                        else:
                            st.info("Vp or Rhob not available – cannot plot geophysical crossplot.")


                else:
                    st.info("Run Rock Properties first to generate Young and UCS logs.")



            # ==================================================
            # HISTOGRAMS
            # ==================================================
            st.subheader("Property Distributions")

            col1, col2 = st.columns(2)

            with col1:
                st.plotly_chart(
                    go.Figure(go.Histogram(x=young, nbinsx=40))
                    .update_layout(title="Young Modulus (GPa)"),
                    use_container_width=True
                )

            with col2:
                st.plotly_chart(
                    go.Figure(go.Histogram(x=ucs, nbinsx=40))
                    .update_layout(title="UCS (MPa)"),
                    use_container_width=True
                )



            

    # =========================
    # INIT DEFAULT COLUMNS
    # =========================
    for col in ["Sv_MPa", "PorePressure_MPa", "Depth_m"]:
        if col not in df.columns:
            df[col] = np.nan
            
            
    # ==================================================
    # Stress & Pore Pressure Tab
    # ==================================================
    with tab2:
        st.subheader("In-situ Stress & Pore Pressure")

        # -------------------------
        # DEPTH
        # -------------------------
        # sebelumnya ada: depth_unit = st.selectbox(...)
        # dan depth = depth_raw.values if hasattr(depth_raw, "values") else depth_raw

        # update jadi
        depth_unit = st.selectbox("Depth Unit", ["m", "ft"])
        depth_raw = df.index.values.astype(float)
        depth_m = depth_to_meter(depth_raw, depth_unit)  # selalu meter
        df["Depth_m"] = depth_m



        st.divider()

        # ==================================================
        # VERTICAL STRESS (Sv)
        # ==================================================
        st.subheader("Vertical Stress (Sv)")

        rhob_col = st.selectbox(
            "Density Log (RHOB)",
            df.columns,
            key="stress_rhob_col"
        )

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
            dt_col = st.selectbox(
                "Sonic Log (DT)",
                df.columns,
                key="pp_dt_col"
            )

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
                df.columns,
                key="pp_rt_col"
            )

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
                df.columns,
                key="pp_rhob_col"
            )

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
                df.columns,
                key="pp_vp_col"
            )

            vp_unit = st.selectbox(
                "Velocity Unit",
                ["m/s", "ft/s", "dt_us_per_ft"],
                key="pp_vp_unit"
            )

            A = st.number_input("Bowers A", value=4.5)
            B = st.number_input("Bowers B", value=0.6)
            V0 = st.number_input("Vp0 (m/s)", value=1500.0)

        # ==================================================
        # CALCULATE
        # ==================================================
        if st.button("🌋 Calculate Stress & Pore Pressure"):

            # ---------- Sv ----------
            rhob_sv = df[rhob_col].astype(float).values
            if rhob_unit == "g/cc":
                rhob_sv *= 1000
            elif rhob_unit == "lb/ft3":
                rhob_sv *= 16.0185

            sv = calculate_vertical_stress(
                rhob_sv, depth_m, "kg/m3", depth_unit
            )
            add_column("Sv_MPa", sv)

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

                pp_curves.append(
                    calculate_pore_pressure_eaton_sonic(
                        sv, depth, dt, dt_normal, exp_sonic, depth_unit
                    )
                )

            if pp_method in ["Eaton (Resistivity)", "Hybrid"]:
                pp_curves.append(
                    calculate_pore_pressure_eaton_resistivity(
                        sv, depth, df[rt_col].values, rt_normal, exp_rt, depth_unit
                    )
                )

            if pp_method in ["Eaton (Density)", "Hybrid"] and rhob_pp_col is not None:

                rhob_pp = df[rhob_pp_col].astype(float).values

                if rhob_pp_unit == "g/cc":
                    rhob_pp = rhob_pp * 1000
                elif rhob_pp_unit == "lb/ft3":
                    rhob_pp = rhob_pp * 16.0185
                # else: already kg/m3

                pp_den = calculate_pore_pressure_density(
                    rhob=rhob_pp,
                    rhob_normal=rhob_normal,
                    depth=depth,
                    sv=sv,
                    rhob_unit="kg/m3",
                    depth_unit=depth_unit
                )

                pp_curves.append(pp_den)


            if pp_method in ["Bowers", "Hybrid"]:
                pp_curves.append(
                    calculate_pore_pressure_bowers(
                        df[vp_col].values, sv, vp_unit, A, B, V0
                    )
                )

            pp_final = np.nanmean(pp_curves, axis=0)
            ph = hydrostatic_pressure(depth, depth_unit)





            add_column("PorePressure_MPa", np.clip(pp_final, ph, sv))
            df["Depth_m"] = depth_to_meter(depth, depth_unit)
            # simpan ke session_state agar bisa dipakai di preview
            # st.session_state["rhob_normal"] = rhob_normal
            # merge_df(df)

            # ===============================
            # HORIZONTAL STRESS CALCULATION
            # ===============================
            nu = np.clip(df["Poisson_Ratio"], 0.15, 0.35)

            Shmin_MPa = horizontal_stress(
                df["Sv_MPa"],
                df["PorePressure_MPa"],
                nu
            )
            
            add_column("Shmin_MPa", Shmin_MPa)
            # ===============================
            # ZOBACK SHMAX (CONSISTENT)
            # ===============================
            mu = 0.6
            R = ((1 + mu**2)**0.5 + mu)**2

            Sv_eff = df["Sv_MPa"] - df["PorePressure_MPa"]
            Shmax_MPa = Sv_eff * R + df["PorePressure_MPa"]
            add_column("Shmax_MPa", Shmax_MPa)

            st.success("Stress & Pore Pressure calculated successfully ✅")
            
            set_result("geomechanics", "stress_pp", {
                "Sv": sv,
                "Pp": pp_final
            })

            # ==================================================
            # PREVIEW TABLE – Stress & Pore Pressure
            # ==================================================
            df = get_df()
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


    # ==================================================
    # MUD WINDOW
    # ==================================================
    with tab3:
        st.subheader("Mud Window & Wellbore Stability")
        st.caption("⚠️ Indicative only – not for drilling design")

        # Pastikan semua data geomech tersedia
        required_cols = {"Depth_m", "Sv_MPa", "PorePressure_MPa", "UCS_MPa", "Poisson_Ratio"}
        if required_cols.issubset(df.columns):
            depth = df["Depth_m"]
            pp = np.nanmean(df["PorePressure_MPa"])
            nu = np.clip(df["Poisson_Ratio"], 0.15, 0.35)
            shmin = horizontal_stress(df["Sv_MPa"], df["PorePressure_MPa"], nu)

            # Collapse & Fracture Pressure
            df["CollapsePressure_MPa"] = breakout_pressure(df["UCS_MPa"], shmin, df["PorePressure_MPa"])
            df["FracturePressure_MPa"] = tensile_pressure(df["PorePressure_MPa"], df["Sv_MPa"], k=0.9)

            # Convert to Mud Weight (ppg)
            df["MW_Collapse_ppg"] = pressure_to_mudweight_ppg(df["CollapsePressure_MPa"], df["Depth_m"])
            df["MW_Fracture_ppg"] = fracture_mw_ppg(df["PorePressure_MPa"], df["Sv_MPa"], df["Depth_m"], k=0.9)

            # ================================
            # PLOT Mud Window – Semua overlay
            # ================================
            fig = go.Figure()

            # Shading Mud Window
            fig.add_trace(go.Scatter(
                x=np.concatenate([df["CollapsePressure_MPa"], df["FracturePressure_MPa"][::-1]]),
                y=np.concatenate([df["Depth_m"], df["Depth_m"][::-1]]),
                fill="toself",
                fillcolor="rgba(0,200,0,0.25)",
                line=dict(color="rgba(0,0,0,0)"),
                name="Mud Window"
            ))

            # Pressure curves
            fig.add_trace(go.Scatter(x=df["CollapsePressure_MPa"], y=df["Depth_m"], name="Collapse Pressure", line=dict(color="red")))
            fig.add_trace(go.Scatter(x=df["FracturePressure_MPa"], y=df["Depth_m"], name="Fracture Pressure", line=dict(color="blue")))
            fig.add_trace(go.Scatter(x=df["Sv_MPa"], y=df["Depth_m"], name="Overburden (Sv)", line=dict(color="cyan", dash="dash")))

            # Mud weight curves (overlay ke axis yang sama, dengan skala ppg)
            # Skala tekanan dan mud weight berbeda, jadi kita bisa normalisasi atau tampilkan skala sebagai secondary unit di hover
            fig.add_trace(go.Scatter(
                x=df["MW_Collapse_ppg"] * 1.5,  # factor supaya terlihat di scale MPa (opsional adjust)
                y=df["Depth_m"],
                name="MW Collapse (ppg)",
                line=dict(color="orange", dash="dot"),
                hovertemplate="Depth: %{y} m<br>MW Collapse: %{x:.2f} ppg"
            ))
            fig.add_trace(go.Scatter(
                x=df["MW_Fracture_ppg"] * 1.5,  # factor supaya terlihat di scale MPa (opsional adjust)
                y=df["Depth_m"],
                name="MW Fracture (ppg)",
                line=dict(color="purple", dash="dot"),
                hovertemplate="Depth: %{y} m<br>MW Fracture: %{x:.2f} ppg"
            ))

            fig.update_layout(
                yaxis=dict(autorange="reversed", title="Depth (m)"),
                xaxis=dict(title="Pressure (MPa) / Mud Weight (scaled)"),
                height=720,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )

            st.plotly_chart(fig, use_container_width=True)

            add_column("CollapsePressure_MPa", df["CollapsePressure_MPa"].values)
            add_column("FracturePressure_MPa", df["FracturePressure_MPa"].values)
            add_column("MW_Collapse_ppg", df["MW_Collapse_ppg"].values)
            add_column("MW_Fracture_ppg", df["MW_Fracture_ppg"].values)

            set_result("geomechanics", "mud_window", {
                "collapse": df["CollapsePressure_MPa"],
                "fracture": df["FracturePressure_MPa"]
            })
            
            # ================================
            # Mud Window QC
            # ================================
            mw_window = np.nanmean(df["MW_Fracture_ppg"] - df["MW_Collapse_ppg"])
            if mw_window < 1.0:
                st.warning("⚠️ Very narrow mud window (< 1 ppg)")
            else:
                st.success(f"✅ Mud window OK (~{mw_window:.2f} ppg)")
            st.divider()
            # ================================
            # PREVIEW TABLE – Gabungan Rock Properties + Stress + Mud Window
            # ================================
            preview_mud = df[[
                "Sv_MPa", "PorePressure_MPa", "UCS_MPa", "Poisson_Ratio",
                "CollapsePressure_MPa", "FracturePressure_MPa",
                "MW_Collapse_ppg", "MW_Fracture_ppg"
            ]].copy()

            # Bisa ubah nama kolom lebih friendly
            preview_mud.rename(columns={
                "Sv_MPa": "Overburden Sv (MPa)",
                "PorePressure_MPa": "Pore Pressure (MPa)",
                "UCS_MPa": "UCS (MPa)",
                "Poisson_Ratio": "Poisson Ratio",
                "CollapsePressure_MPa": "Collapse Pressure (MPa)",
                "FracturePressure_MPa": "Fracture Pressure (MPa)",
                "MW_Collapse_ppg": "MW Collapse (ppg)",
                "MW_Fracture_ppg": "MW Fracture (ppg)"
            }, inplace=True)

            st.subheader("Preview Table – Mud Window & Rock Properties")
            st.dataframe(preview_mud, use_container_width=True, height=420)

        else:
            st.info("Run Rock Properties & Stress first.")


    # ==================================================
    # STRESS POLYGON – ZOBACK (FINAL & PHYSICALLY CONSISTENT)
    # ==================================================
    with tab4:
        st.subheader("Stress Polygon & Faulting Regime (Zoback)")

        # --------------------------------------------------
        # REQUIRED INPUT
        # --------------------------------------------------
        required_cols = {"Sv_MPa", "PorePressure_MPa", "Poisson_Ratio"}
        if not required_cols.issubset(df.columns):
            st.warning("Run Stress & Pore Pressure calculation first.")
        else:

            # --------------------------------------------------
            # UNIT SELECTION
            # --------------------------------------------------
            unit = st.selectbox("Select Unit", ["MPa", "psi"], key="polygon_unit")
            conv = 1.0 if unit == "MPa" else 145.038

            # --------------------------------------------------
            # MEAN TOTAL STRESSES (FROM LOGS)
            # --------------------------------------------------
            Sv = np.nanmean(df["Sv_MPa"]) * conv
            Pp = np.nanmean(df["PorePressure_MPa"]) * conv
            nu = np.nanmean(df["Poisson_Ratio"])

            # --------------------------------------------------
            # EFFECTIVE VERTICAL STRESS
            # --------------------------------------------------
            Sv_eff = Sv - Pp

            # --------------------------------------------------
            # ZOBACK FRICTION PARAMETER
            # --------------------------------------------------
            mu = st.slider(
                "Friction coefficient (μ)",
                min_value=0.4,
                max_value=0.8,
                value=0.6,
                step=0.05
            )

            # Zoback friction factor
            R = ((1 + mu**2)**0.5 + mu)**2

            # --------------------------------------------------
            # Shmin & Shmax (TOTAL STRESS)
            # Priority:
            # 1. Use values from Stress & PP tab if available
            # 2. Otherwise compute internally
            # --------------------------------------------------
            if {"Shmin_MPa", "Shmax_MPa"}.issubset(df.columns):
                Shmin = np.nanmean(df["Shmin_MPa"]) * conv
                Shmax = np.nanmean(df["Shmax_MPa"]) * conv
            else:
                # Uniaxial strain assumption
                Shmin = horizontal_stress(Sv, Pp, nu)
                # Strike-slip upper bound (Zoback)
                Shmax = Sv_eff * R + Pp

            # --------------------------------------------------
            # SANITY CHECK (SOFT QC)
            # --------------------------------------------------
            if not (Shmin <= Sv <= Shmax):
                st.warning(
                    "Stress ordering slightly violated (Shmin ≤ Sv ≤ Shmax). "
                    "Possible causes: PP too high, density issue, or Poisson ratio."
                )

            # ==================================================
            # BUILD ZOBACK STRESS POLYGON (EFFECTIVE STRESS SPACE)
            # ==================================================

            # Effective Shmin range
            Shmin_eff_range = np.linspace(
                0.05 * Sv_eff,
                0.95 * Sv_eff,
                300
            )

            # Zoback bounds (EFFECTIVE)
            Shmax_eff_NF = Shmin_eff_range * R           # Normal Faulting
            Shmax_eff_SS = np.full_like(
                Shmin_eff_range,
                Sv_eff * R
            )                                            # Strike-slip
            Shmin_eff_RF = Sv_eff / R                    # Reverse Faulting (vertical)

            # Convert back to TOTAL stress
            Shmin_range = Shmin_eff_range + Pp
            Shmax_NF = Shmax_eff_NF + Pp
            Shmax_SS = Shmax_eff_SS + Pp
            Shmin_RF = Shmin_eff_RF + Pp

            # ==================================================
            # PLOT
            # ==================================================
            fig = go.Figure()

            # Polygon fill
            fig.add_trace(go.Scatter(
                x=np.concatenate([Shmin_range, Shmin_range[::-1]]),
                y=np.concatenate([Shmax_NF, Shmax_SS[::-1]]),
                fill="toself",
                fillcolor="rgba(0,150,255,0.25)",
                line=dict(color="rgba(0,0,0,0)"),
                name="Zoback Stress Polygon"
            ))

            # Boundary lines
            fig.add_trace(go.Scatter(
                x=Shmin_range,
                y=Shmax_NF,
                line=dict(color="green"),
                name="Normal Faulting Limit"
            ))

            fig.add_trace(go.Scatter(
                x=Shmin_range,
                y=Shmax_SS,
                line=dict(color="blue", dash="dash"),
                name="Strike-Slip Limit"
            ))

            fig.add_trace(go.Scatter(
                x=[Shmin_RF, Shmin_RF],
                y=[Pp, Shmax * 1.1],
                line=dict(color="red", dash="dot"),
                name="Reverse Faulting Limit"
            ))

            # --------------------------------------------------
            # ACTUAL STRESS POINT (TOTAL STRESS)
            # --------------------------------------------------
            fig.add_trace(go.Scatter(
                x=[Shmin],
                y=[Shmax],
                mode="markers",
                marker=dict(size=10, color="cyan"),
                name="Current Stress State"
            ))

            # --------------------------------------------------
            # FAULTING REGIME INTERPRETATION
            # --------------------------------------------------
            if Sv >= Shmax >= Shmin:
                regime = "Normal Faulting"
            elif Shmax >= Sv >= Shmin:
                regime = "Strike-Slip Faulting"
            elif Shmax >= Shmin >= Sv:
                regime = "Reverse Faulting"
            else:
                regime = "Unphysical Stress State"

            # --------------------------------------------------
            # LAYOUT
            # --------------------------------------------------
            fig.update_layout(
                xaxis_title=f"Shmin ({unit})",
                yaxis_title=f"Shmax ({unit})",
                title="Zoback Stress Polygon (Total Stress)",
                height=520,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02
                )
            )

            st.plotly_chart(fig, use_container_width=True)
            st.success(f"Faulting Regime: {regime}")

            st.caption(
                "Stress polygon constructed using effective stress and "
                "frictional faulting theory (Zoback, 2007). "
                "Black dot represents mean in-situ stress."
            )

    # ==================================================
    # TAB 5 — FAILURE ANALYSIS (STANDALONE / TESTING)
    # ==================================================
    with tab5:
        st.subheader("⚖️ Failure Analysis – Interactive Zoback & Mohr")

        st.caption(
            "Standalone failure analysis for testing & sensitivity study. "
            "All inputs are assumed in **psi** (no unit conversion). "
            "Independent from logs, rock properties, and stress calculation."
        )

        # ==================================================
        # INPUTS — ZOBACK GRAM
        # ==================================================
        st.markdown("### 📐 Zoback Stress Polygon (Empirical)")

        col1, col2 = st.columns(2)

        with col1:
            Sv = st.number_input("Vertical Stress Sv (psi)", value=11000.0, step=500.0)
            Pp = st.number_input("Pore Pressure Pp (psi)", value=4400.0, step=200.0)
            Pm = st.number_input("Mud Pressure Pm (psi)", value=5900.0, step=200.0)

        with col2:
            sh_ratio = st.slider("Shmin / Sv ratio", 0.3, 0.9, 0.6, 0.05)
            alpha = st.slider("SHmax multiplier (α)", 2.0, 4.0, 3.1, 0.1)
            Wbo = st.slider("Breakout Width (deg)", 0, 90, 0, 5)

        C0 = st.number_input("UCS / Cohesion Proxy C0 (psi)", value=14000.0, step=1000.0)

        show_tensile = st.checkbox("Show Tensile Fracture Line", value=True)
        show_breakout = st.checkbox("Show Wellbore Breakout Line", value=True)

        # ==================================================
        # ZOBACK GRAM PLOT
        # ==================================================
        from utils.zoback_gram import plot_zoback_gram

        zoback_fig = plot_zoback_gram(
            Sv=Sv,
            Pp=Pp,
            Pm=Pm,
            C0=C0,
            Wbo=Wbo,
            sh_ratio=sh_ratio,
            alpha=alpha,
            unit="psi",
            show_tensile=show_tensile,
            show_breakout=show_breakout,
        )

        st.pyplot(zoback_fig, use_container_width=False)

        st.divider()

        # ==================================================
        # INPUTS — MOHR COULOMB
        # ==================================================
        from utils.mohr_failure import mohr_coulomb

        st.markdown("### 🟠 Mohr–Coulomb Failure")

        # ==================================================
        # Input User
        # ==================================================
        col1, col2 = st.columns(2)

        with col1:
            sigma1 = st.number_input("σ₁ – Maximum Stress", value=11000.0, step=500.0)
            sigma2 = st.number_input("σ₂ – Intermediate Stress", value=8500.0, step=500.0)
            sigma3 = st.number_input("σ₃ – Minimum Stress", value=6000.0, step=500.0)

        with col2:
            cohesion = st.number_input("Cohesion", value=3000.0, step=200.0)
            friction_angle = st.slider("Friction Angle φ (deg)", min_value=10, max_value=45, value=30, step=1)
            unit = st.selectbox("Unit", ["psi", "MPa", "Pa"])

        # ==================================================
        # MOHR CIRCLE PLOT
        # ==================================================
        mohr_fig, failure = mohr_coulomb(
            sigma1=sigma1,
            sigma2=sigma2,
            sigma3=sigma3,
            cohesion=cohesion,
            friction_angle=friction_angle,
            unit=unit
        )

        st.pyplot(mohr_fig, use_container_width=False)

        # ==================================================
        # Status Failure
        # ==================================================
        if failure:
            st.error("⚠️ Failure predicted (Mohr–Coulomb criterion exceeded)")
        else:
            st.success("✅ Stable (no failure predicted)")


    # ==================================================
    # ML PREDICTION
    # ==================================================
    with tab6:
        st.subheader("🧠 ML-Based Property Prediction")
        st.caption("Each input log produces its own ML-derived curve + heatmap")

        if not SKLEARN_AVAILABLE:
            st.warning("scikit-learn not installed")
            st.stop()

        # ---------------------------
        # USER INPUT
        # ---------------------------
        df = get_df()  # 🔥 selalu ambil terbaru

        target = st.selectbox(
            "Target Property",
            ["UCS_MPa", "Young_GPa"],  # 🔥 FIX nama column
            key="geomech_ml_target"
        )

        features = st.multiselect(
            "Input Logs (2 or more)",
            df.columns,
            default=[c for c in ["RHOB", "DT"] if c in df.columns],
            key="geomech_ml_features"
        )

        if len(features) < 2:
            st.warning("Select at least 2 input logs")
            st.stop()

        if target not in df.columns:
            st.info("Run Rock Properties first to generate target")
            st.stop()

        # ---------------------------
        # RUN ML
        # ---------------------------
        if st.button("Run ML Prediction"):

            clean = df[features + [target]].dropna()
            if len(clean) < 50:
                st.warning("Not enough clean data (<50 samples)")
                st.stop()

            X = clean[features]
            y = clean[target]

            model = RandomForestRegressor(
                n_estimators=300,
                max_depth=12,
                random_state=42
            )
            model.fit(X, y)

            baseline = model.predict(df[features])

            # ---------------------------
            # PER-LOG CONTRIBUTION
            # ---------------------------
            for feat in features:
                X_mod = df[features].copy()
                X_mod[feat] = X_mod[feat].mean()

                contrib = baseline - model.predict(X_mod)

                col_name = f"{target}_ML_from_{feat}"

                # 🔥 IMPORTANT: overwrite, bukan duplicate
                add_column(col_name, contrib)

            # 🔥 simpan metadata
            set_result("geomechanics", "ml", {
                "target": target,
                "features": features
            })

            st.success("ML prediction & per-log curves generated ✅")

        # ==================================================
        # 🔥 RENDER (OUTSIDE BUTTON → PERSISTENT)
        # ==================================================
        ml_res = get_result("geomechanics", "ml")

        if not ml_res:
            st.info("Run ML Prediction first")
            st.stop()

        df = get_df()  # 🔥 refresh lagi

        target = ml_res["target"]
        features = ml_res["features"]

        # ==================================================
        # PLOT 1 — ML CURVES
        # ==================================================
        fig = go.Figure()

        plotted = False

        for feat in features:
            col_name = f"{target}_ML_from_{feat}"

            if col_name in df.columns:
                fig.add_trace(go.Scatter(
                    x=df[col_name],
                    y=df.index,
                    name=f"ML from {feat}"
                ))
                plotted = True

        if plotted:
            fig.update_layout(
                title=f"{target} – ML Prediction per Input Log",
                yaxis=dict(autorange="reversed", title="Depth"),
                xaxis=dict(title=target),
                height=600
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("ML columns not found — rerun ML")

        # ==================================================
        # PLOT 2 — HEATMAP
        # ==================================================
        heatmap_data = {}

        for feat in features:
            if feat not in df.columns:
                continue

            X_perm = df[features].copy()
            X_perm[feat] = np.random.permutation(X_perm[feat].values)

            # fallback kalau model tidak ada
            try:
                perm_pred = model.predict(X_perm)
                heatmap_data[feat] = np.abs(baseline - perm_pred)
            except:
                continue

        if heatmap_data:
            heat_df = pd.DataFrame(heatmap_data, index=df.index)
            heat_df = heat_df.div(heat_df.sum(axis=1), axis=0)

            fig_hm = go.Figure(
                data=go.Heatmap(
                    z=heat_df.T.values,
                    x=heat_df.index,
                    y=heat_df.columns,
                    colorscale="Viridis",
                    colorbar=dict(title="Relative Importance")
                )
            )

            fig_hm.update_layout(
                title="ML Relative Log Importance vs Depth",
                xaxis_title="Depth",
                yaxis_title="Input Log",
                height=400 + 30 * len(features)
            )

            st.plotly_chart(fig_hm, use_container_width=True)
