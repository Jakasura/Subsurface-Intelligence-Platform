import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from utils.state_manager import get_masked_df
from .geomech_core import horizontal_stress

from .debug.debug_stress_polygon import debug_stress_polygon

def render_stress_polygon_tab():
    st.subheader("Stress Polygon & Faulting Regime (Zoback - Advanced)")
    st.caption("⚠️ Indicative only – not for drilling design")

    df = get_masked_df()
    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

    required_cols = {"Sv_MPa", "PorePressure_MPa", "Poisson_Ratio"}
    if not required_cols.issubset(df.columns):
        st.info("Run Stress & Pore Pressure calculation first.")
        return

    # --------------------------------------------------
    # UNIT
    # --------------------------------------------------
    unit = st.selectbox("Select Unit", ["MPa", "psi"], key="polygon_unit")
    conv = 1.0 if unit == "MPa" else 145.038

    # --------------------------------------------------
    # CLEAN DATA (CRITICAL FIX 🔥)
    # --------------------------------------------------
    df_clean = df.copy()

    mask_valid = (
        np.isfinite(df_clean["Sv_MPa"]) &
        np.isfinite(df_clean["PorePressure_MPa"]) &
        np.isfinite(df_clean["Poisson_Ratio"]) &
        (df_clean["Sv_MPa"] > 0) &
        (df_clean["PorePressure_MPa"] > 0) &
        (df_clean["Sv_MPa"] > df_clean["PorePressure_MPa"] * 0.9)
    )

    df_clean = df_clean.loc[mask_valid].sort_values("Depth_m").reset_index(drop=True)

    if df_clean.empty:
        st.error("No valid data for stress polygon.")
        return

    # --------------------------------------------------
    # DEPTH MODE (NEW 🔥)
    # --------------------------------------------------
    mode = st.radio("Analysis Mode", ["Mean (Legacy)", "Depth-based"], horizontal=True)

    if mode == "Depth-based":

        depth_min = float(df_clean["Depth_m"].min())
        depth_max = float(df_clean["Depth_m"].max())

        depth_val = st.slider(
            "Select Depth (m)",
            min_value=depth_min,
            max_value=depth_max,
            value=float(df_clean["Depth_m"].median()),
            step=0.5
        )

        idx = (np.abs(df_clean["Depth_m"] - depth_val)).argmin()

        Sv_raw = df_clean["Sv_MPa"].iloc[idx]
        Pp_raw = df_clean["PorePressure_MPa"].iloc[idx]
        nu = df_clean["Poisson_Ratio"].iloc[idx]

        if "Depth_m" in df_clean.columns:
            depth_val = df_clean["Depth_m"].iloc[idx]
            depth_label = f"Depth: {depth_val:.1f} m"
        else:
            depth_label = f"Depth Index: {idx}"
        st.write(f"Depth: {depth_val:.1f} m")
    else:
        Sv_raw = df_clean["Sv_MPa"].mean()
        Pp_raw = df_clean["PorePressure_MPa"].mean()
        nu = df_clean["Poisson_Ratio"].mean()

        depth_label = "Mean Values"

    # Convert AFTER physics
    Sv = Sv_raw * conv
    Pp = Pp_raw * conv

    # --------------------------------------------------
    # QC CHECKS (NEW 🔥)
    # --------------------------------------------------
    if Sv_raw <= Pp_raw:
        st.warning(
            "Pore pressure ≥ vertical stress. "
            "Possible overpressure or bad data. Plot still shown."
        )

    if not (0 < nu < 0.5):
        st.warning("Poisson ratio outside physical range (0–0.5).")

    # --------------------------------------------------
    # EFFECTIVE STRESS
    # --------------------------------------------------
    Sv_eff = Sv_raw - Pp_raw

    # --------------------------------------------------
    # FRICTION
    # --------------------------------------------------
    mu = st.slider("Friction coefficient (μ)", 0.4, 0.8, 0.6, 0.05)
    R = ((1 + mu**2)**0.5 + mu)**2

    # --------------------------------------------------
    # STRESS CALCULATION (FIXED UNIT BUG 🔥)
    # --------------------------------------------------
    if {"Shmin_MPa", "Shmax_MPa"}.issubset(df_clean.columns):
        if mode == "Depth-based":
            Shmin_raw = df_clean["Shmin_MPa"].iloc[idx]
            Shmax_raw = df_clean["Shmax_MPa"].iloc[idx]
        else:
            Shmin_raw = np.nanmean(df_clean["Shmin_MPa"])
            Shmax_raw = np.nanmean(df_clean["Shmax_MPa"])
    else:
        Shmin_raw = horizontal_stress(Sv_raw, Pp_raw, nu)
        Shmax_raw = Sv_eff * R + Pp_raw

    if not np.isfinite(Shmin_raw) or not np.isfinite(Shmax_raw):
        st.warning("Shmin/Shmax invalid → fallback to model")
        Shmin_raw = horizontal_stress(Sv_raw, Pp_raw, nu)
        Shmax_raw = Sv_eff * R + Pp_raw

    # Convert to display unit
    Shmin = Shmin_raw * conv
    Shmax = Shmax_raw * conv

    # --------------------------------------------------
    # SANITY CHECK
    # --------------------------------------------------
    if not (Shmin_raw <= Sv_raw <= Shmax_raw):
        st.warning("Stress ordering violated (Shmin ≤ Sv ≤ Shmax).")

    if Sv_eff <= 1e-6:
        st.warning("Effective stress ~0 → polygon collapses (overpressure condition).")
        
        # fallback supaya tetap terlihat
        Sv_eff = max(Sv_eff, 0.1)

    # --------------------------------------------------
    # BUILD POLYGON (PHYSICALLY CORRECT 🔥)
    # --------------------------------------------------
    Shmin_eff_min = Sv_eff / R
    Shmin_eff_max = Sv_eff

    Shmin_eff_range = np.linspace(Shmin_eff_min, Shmin_eff_max, 300)

    Shmax_eff_NF = Shmin_eff_range * R
    Shmax_eff_SS = np.full_like(Shmin_eff_range, Sv_eff * R)
    Shmin_eff_RF = Sv_eff / R

    # Convert to TOTAL
    Shmin_range = (Shmin_eff_range + Pp_raw) * conv
    Shmax_NF = (Shmax_eff_NF + Pp_raw) * conv
    Shmax_SS = (Shmax_eff_SS + Pp_raw) * conv
    Shmin_RF = (Shmin_eff_RF + Pp_raw) * conv

    # --------------------------------------------------
    # PLOT
    # --------------------------------------------------
    fig = go.Figure()

    # Polygon
    fig.add_trace(go.Scatter(
        x=np.concatenate([Shmin_range, Shmin_range[::-1]]),
        y=np.concatenate([Shmax_NF, Shmax_SS[::-1]]),
        fill="toself",
        fillcolor="rgba(0,150,255,0.2)",
        line=dict(color="rgba(0,0,0,0)"),
        name="Stress Polygon"
    ))

    # Boundaries
    fig.add_trace(go.Scatter(
        x=Shmin_range,
        y=Shmax_NF,
        line=dict(color="green"),
        name="Normal Faulting"
    ))

    fig.add_trace(go.Scatter(
        x=Shmin_range,
        y=Shmax_SS,
        line=dict(color="blue", dash="dash"),
        name="Strike-Slip"
    ))

    fig.add_trace(go.Scatter(
        x=[Shmin_RF, Shmin_RF],
        # y=[min(Shmax_NF), max(Shmax_SS)],
        y=[min(Shmax_NF.min(), Shmax_SS.min()),
        max(Shmax_NF.max(), Shmax_SS.max())],
        line=dict(color="red", dash="dot"),
        name="Reverse Faulting"
    ))

    min_val = min(Shmin_range.min(), Shmax_NF.min())
    max_val = max(Shmin_range.max(), Shmax_SS.max())

    fig.add_trace(go.Scatter(
        x=[min_val, max_val],
        y=[min_val, max_val],
        line=dict(color="white", dash="dot"),
        name="Shmax = Shmin"
    ))

    # Stress point
    fig.add_trace(go.Scatter(
        x=[Shmin],
        y=[Shmax],
        mode="markers",
        marker=dict(size=10, color="cyan"),
        name="Current State"
    ))

    # --------------------------------------------------
    # REGIME (WITH TOLERANCE 🔥)
    # --------------------------------------------------
    regime = "Undefined"
    tol = 0.05 * Sv_raw

    if abs(Sv_raw - Shmax_raw) < tol:
        regime = "Transition (SS/NF)"
    elif Sv_raw >= Shmax_raw >= Shmin_raw:
        regime = "Normal Faulting"
    elif Shmax_raw >= Sv_raw >= Shmin_raw:
        regime = "Strike-Slip Faulting"
    elif Shmax_raw >= Shmin_raw >= Sv_raw:
        regime = "Reverse Faulting"
    else:
        regime = "Unphysical"

    # --------------------------------------------------
    # LAYOUT
    # --------------------------------------------------
    fig.update_layout(
        xaxis_title=f"Shmin ({unit})",
        yaxis_title=f"Shmax ({unit})",
        title=f"Zoback Stress Polygon ({depth_label})",
        height=550,
        legend=dict(orientation="h", y=1.02)
    )

    st.plotly_chart(fig, use_container_width=True)
    if Shmax < Shmin:
        st.error("Unphysical: Shmax < Shmin")
    if Shmax > max(Shmax_SS) or Shmin < min(Shmin_range):
        st.warning("Stress state outside polygon envelope")

    if st.checkbox("🧪 Run Stress Polygon Debug"):

        result = debug_stress_polygon(
            depth_m=df_clean["Depth_m"].values,
            sv=df_clean["Sv_MPa"].values,
            pp=df_clean["PorePressure_MPa"].values,
            poisson=df_clean["Poisson_Ratio"].values,
            shmin=np.full(len(df_clean), Shmin_raw),
            shmax=np.full(len(df_clean), Shmax_raw),
            mu=mu,
            R=R,
            regime=regime
        )

        st.write("Debug Summary:", result)
    # --------------------------------------------------
    # OUTPUT PANEL (NEW 🔥)
    # --------------------------------------------------
    st.success(f"Faulting Regime: {regime}")

    st.write({
        "Sv": round(Sv, 2),
        "Shmin": round(Shmin, 2),
        "Shmax": round(Shmax, 2),
        "Pp": round(Pp, 2),
        "μ": mu
    })

    st.write({
        "Sv_raw": Sv_raw,
        "Pp_raw": Pp_raw,
        "Sv_eff": Sv_eff
    })

    st.write(df_clean[["Depth_m","Sv_MPa","PorePressure_MPa"]].head(20))

    st.caption(
        "Advanced stress polygon using effective stress, frictional limits, "
        "and depth-aware evaluation (Zoback, 2007)."
    )