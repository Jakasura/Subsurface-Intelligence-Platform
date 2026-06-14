import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from utils.state_manager import get_masked_df
from .geomech_core import horizontal_stress

# ==================================================
# STRESS POLYGON – ZOBACK (FINAL & PHYSICALLY CONSISTENT)
# ==================================================
def render_stress_polygon_tab():
    st.subheader("Stress Polygon & Faulting Regime (Zoback)")
    df = get_masked_df()  # ✅ FIX
    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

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