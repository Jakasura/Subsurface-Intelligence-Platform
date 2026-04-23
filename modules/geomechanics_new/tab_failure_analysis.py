import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go


from .zoback_gram_interactive import plot_zoback_gram
from .mohr_failure_interactive import mohr_coulomb

from .debug.debug_failure_analysis import debug_failure_analysis

# ==================================================
# TAB 5 — FAILURE ANALYSIS (STANDALONE / TESTING)
# ==================================================
def render_failure_analysis():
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
    # New
    # zoback_fig = plot_zoback_gram(
    #     Sv=Sv,
    #     Pp=Pp,
    #     Pm=Pm,
    #     C0=C0,
    #     Wbo=Wbo,
    #     sh_ratio=sh_ratio,
    #     alpha=alpha,
    #     unit="psi",
    #     show_tensile=show_tensile,
    #     show_breakout=show_breakout,
    # )

    # st.pyplot(zoback_fig, use_container_width=False)

    # Interactive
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
        theme="dark"   # optional
    )

    st.plotly_chart(zoback_fig, use_container_width=False)

    st.divider()

    # ==================================================
    # INPUTS — MOHR COULOMB
    # ==================================================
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
    # New
    # mohr_fig, failure = mohr_coulomb(
    #     sigma1=sigma1,
    #     sigma2=sigma2,
    #     sigma3=sigma3,
    #     cohesion=cohesion,
    #     friction_angle=friction_angle,
    #     unit=unit
    # )

    # st.pyplot(mohr_fig, use_container_width=False)

    # Interactive
    fig, failure = mohr_coulomb(
        sigma1=sigma1,
        sigma2=sigma2,
        sigma3=sigma3,
        cohesion=cohesion,
        friction_angle=friction_angle,
        theme="dark"
    )

    st.plotly_chart(fig, use_container_width=False)

    if st.button("Run Debug QC"):
        result = debug_failure_analysis(
            Sv, Pp, Pm, C0,
            sh_ratio, alpha, Wbo,
            sigma1, sigma2, sigma3,
            cohesion, friction_angle
        )

        st.json(result)
        st.success("Debug QC completed")

    # ==================================================
    # Status Failure
    # ==================================================
    if failure:
        st.error("⚠️ Failure predicted (Mohr–Coulomb criterion exceeded)")
    else:
        st.success("✅ Stable (no failure predicted)")