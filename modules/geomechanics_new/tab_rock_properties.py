import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from utils.state_manager import get_masked_df, add_column, set_result, get_grouped_curve_options_geomech, get_meta
from .geomech_core import calculate_dynamic_elastic, dynamic_to_static_young, rhob_to_kgm3
from .geomech_core import ucs_horsrud, ucs_mcnally, ucs_bradford

from .debug.debug_rock_properties import debug_rock_properties

# ==================================================
# ROCK PROPERTIES (FULL + QC + LITHO)
# ==================================================
def render_rock_properties():
    st.subheader("Elastic & Rock Strength Properties")
    st.caption("⚠️ Empirical correlations – quick-look geomechanics (QC guarded)")

    df = get_masked_df()  # ✅ FIX
    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

    # ==================================================
    # DEPTH HANDLING (FIXED LIKE PP STRESS TAB)
    # ==================================================
    st.markdown("### Curve Settings")

    depth_unit = st.selectbox("Depth Unit", ["m", "ft"], key="rp_depth_unit")

    depth_col = get_meta("depth_column")

    if depth_col not in df.columns:
        from utils.state_manager import detect_depth_column
        depth_col = detect_depth_column(df)

    depth_raw = df[depth_col].astype(float).values

    # convert → always Depth_m
    if depth_unit == "ft":
        depth_m = depth_raw * 0.3048
    else:
        depth_m = depth_raw.copy()

    df["Depth_m"] = depth_m
    df = df.sort_values("Depth_m").reset_index(drop=True)
    add_column("Depth_m", depth_m, source="geomechanics", overwrite=True, unit="m")
   
    # ------------------------------------------------
    # LOG SELECTION
    # ------------------------------------------------
    options, valid_columns = get_grouped_curve_options_geomech()

    col1, col2, col3 = st.columns(3)

    with col1:
        rhob_col = st.selectbox(
            "Density Log (RHOB)",
            options,
            key="rp_rhob_col"
        )
        rhob_unit = st.selectbox(
            "RHOB Unit (as in LAS)",
            ["g/cc", "kg/m3", "lb/ft3"],
            key="rp_rhob_unit"
        )
    if rhob_col not in df.columns:
        st.error("Invalid RHOB selection (header detected)")
        return
        
    with col2:
        dt_col = st.selectbox(
            "Sonic DT Log",
            options,
            key="rp_dt_col"
        )
        dt_unit = st.selectbox(
            "DT Unit (as in LAS)",
            ["µs/ft", "µs/m"],
            key="rp_dt_unit"
        )

    with col3:
        vs_col = st.selectbox(
            "Shear Sonic (Vs / DTS) – optional",
            ["None"] + options,
            key="rp_vs_col_rock"
        )

        vs_unit = st.selectbox(
            "Vs Unit",
            ["m/s", "ft/s", "µs/ft"],
            key="rp_vs_unit_rock"
        )

    if dt_col not in df.columns:
        st.error("Invalid DT selection (header detected)")
        return
        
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
        df = df.sort_values("Depth_m").reset_index(drop=True)
        # ------------------------------------------------
        # RHOB HANDLING → kg/m3
        # ------------------------------------------------
        rhob_input = df[rhob_col].astype(float).values
        rhob_si = rhob_to_kgm3(rhob_input, rhob_unit)

        # ------------------------------------------------
        # DT HANDLING → µs/ft
        # ------------------------------------------------
        dt_input = df[dt_col].astype(float).values
        dt_std = dt_input / 0.3048 if dt_unit == "µs/m" else dt_input.copy()

        # ------------------------------------------------
        # DYNAMIC ELASTIC
        # ------------------------------------------------
        if vs_col != "None" and vs_col in df.columns:
            vs_input = df[vs_col].values
        else:
            vs_input = None
        elastic = calculate_dynamic_elastic(
            dt_std,
            vs_input=vs_input,
            vs_unit=vs_unit,
            rhob=rhob_si,
            rhob_unit="kg/m3",
            guardrail=enable_guardrail
        )

        young_dyn = elastic["young_dyn_gpa"]
        nu = elastic["poisson"]
        vp = elastic["vp_m_s"]
        vs = elastic["vs_m_s"]

        young_dyn = elastic["young_dyn_gpa"]
        young_qc = elastic["qc_flag"]

        young_dyn = np.where(young_qc, np.nan, young_dyn)
        nu = np.where(young_qc, np.nan, nu)
        vp = np.where(young_qc, np.nan, vp)
        vs = np.where(young_qc, np.nan, vs)

        # ------------------------------------------------
        # STATIC ELASTIC (Optional)
        # ------------------------------------------------
        if elastic_type == "Static (Converted from Dynamic)":
            young, young_qc = dynamic_to_static_young(young_dyn, method=static_method)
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
        litho = np.full(len(df), "Unknown", dtype=object)
        litho_conf = np.full(len(df), 0.5)

        litho_conf[litho == "Shale"] = 0.8
        litho_conf[litho == "Sandstone"] = 0.7
        litho_conf[litho == "Carbonate"] = 0.9
        litho[(dt_std > 160) & (rhob_si < 2300)] = "Shale"
        litho[(dt_std < 90) & (rhob_si > 2400)] = "Carbonate"
        litho[(dt_std < 120) & (rhob_si >= 2200) & (rhob_si <= 2400)] = "Sandstone"

        # ------------------------------------------------
        # STORE
        # ------------------------------------------------
        add_column("Young_GPa", young, source="geomechanics", overwrite=True, unit="GPa")
        add_column("Poisson_Ratio", nu, source="geomechanics", overwrite=True, unit="ratio")
        add_column("UCS_MPa", ucs, source="geomechanics", overwrite=True, unit="MPa")
        add_column("Lithology", litho, source="geomechanics", overwrite=True, unit="category")

        set_result("geomechanics", "rock_properties", {
            "young": young,
            "ucs": ucs,
            "poisson": nu,
            "lithology": litho
        })

        set_result("geomechanics", "rock_units", {
            "Depth_m": "m",
            "Young_GPa": "GPa",
            "Poisson_Ratio": "ratio",
            "UCS_MPa": "MPa",
            "Lithology": "category",
            "Vp": "m/s",
            "Vs": "m/s",
            "Rhob": "kg/m3"
        })

        st.success("✅ Rock properties computed with QC-safe workflow")

        st.write("STATE Depth_m MIN/MAX:", df["Depth_m"].min(), df["Depth_m"].max())
        # ==================================================
        # PREVIEW TABLE
        # ==================================================
        st.subheader("Preview – Rock Properties & QC")
        depth_plot = df["Depth_m"].values

        preview = pd.DataFrame({
            "Depth (m)": depth_plot,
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
        fig.add_trace(go.Scatter(x=dt_std, y=depth_plot, name="DT (µs/ft)"))
        fig.add_trace(go.Scatter(x=young, y=depth_plot, name="Young (GPa)", xaxis="x2"))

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

        debug_rock_properties(
            depth_m=depth_plot,
            rhob=rhob_si,
            dt=dt_std,
            young=young,
            ucs=ucs,
            vp=vp,
            vs=vs,
            lithology=litho,
            young_qc=young_qc,
            ucs_qc=ucs_qc
        )
        st.session_state["rp_young"] = young.copy()
        st.session_state["rp_ucs"] = ucs.copy()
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
                y=depth_plot[mask],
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
            y=depth_plot,
            mode="lines",
            line=dict(color="firebrick"),
            name="UCS (MPa)",
            xaxis="x2",
            yaxis="y"
        ))

        # QC flag UCS
        fig.add_trace(go.Scatter(
            x=ucs[ucs_qc],
            y=depth_plot[ucs_qc],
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
            y=depth_plot,
            mode="lines",
            line=dict(color="navy"),
            name="Young (GPa)",
            xaxis="x3",
            yaxis="y"
        ))

        # QC flag Young
        fig.add_trace(go.Scatter(
            x=young[young_qc],
            y=depth_plot[young_qc],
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
        young_plot = st.session_state.get("rp_young", None)
        ucs_plot = st.session_state.get("rp_ucs", None)

        if young_plot is None or ucs_plot is None:
            st.info("Run Rock Properties first")
        else:
            young_clean = np.array(young_plot, dtype=float)
            ucs_clean = np.array(ucs_plot, dtype=float)
            young_clean = young_clean[~np.isnan(young_clean)]
            ucs_clean = ucs_clean[~np.isnan(ucs_clean)]

            if len(young_clean) == 0 or len(ucs_clean) == 0:
                st.warning("Histogram empty after QC filtering (all values are NaN)")
            else:
                st.subheader("Property Distributions")

                col1, col2 = st.columns(2)

                with col1:
                    fig = go.Figure(go.Histogram(x=young_clean, nbinsx=40))
                    fig.update_layout(title="Young Modulus (GPa)")
                    st.plotly_chart(fig, use_container_width=True)

                with col2:
                    fig = go.Figure(go.Histogram(x=ucs_clean, nbinsx=40))
                    fig.update_layout(title="UCS (MPa)")
                    st.plotly_chart(fig, use_container_width=True)