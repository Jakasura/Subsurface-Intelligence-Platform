# utils/help/help_geomechanics.py

import streamlit as st


def help_geomechanics():

    st.subheader("🪨 Geomechanics Module")

    st.markdown("""
    ### Purpose

    This module provides comprehensive geomechanical analysis for well planning,
    drilling safety, and reservoir stability evaluation.

    It enables estimation of rock mechanical properties, in-situ stresses,
    pore pressure, mud window, and wellbore failure risk.
    """)

    st.divider()

    # ============================================================
    # ROCK PROPERTIES
    # ============================================================

    st.markdown("## 🧱 Rock Properties")

    st.markdown("""Estimate elastic and strength properties from well logs.""")

    st.latex(r"V_p = \frac{1}{DT}")

    st.latex(
        r"E = \rho V_s^2 \frac{3V_p^2 - 4V_s^2}{V_p^2 - V_s^2}"
    )

    st.latex(
        r"\nu = \frac{V_p^2 - 2V_s^2}{2(V_p^2 - V_s^2)}"
    )

    st.markdown("""

**Inputs**

• Density log (RHOB)  
• Sonic log (DT)  

**Parameters**

| Symbol | Name | Description | Unit |
|---|---|---|---|
| Vp | P-wave velocity | Velocity of compressional wave through formation | m/s |
| Vs | S-wave velocity | Velocity of shear wave through formation | m/s |
| DT | Sonic slowness | Reciprocal of P-wave velocity | µs/ft or µs/m |
| ρ | Bulk density | Formation bulk density | g/cc or kg/m³ |
| E | Young’s modulus | Rock stiffness or resistance to elastic deformation | GPa or psi |
| ν | Poisson’s ratio | Ratio of transverse strain to axial strain | dimensionless |

**Outputs**

• Young's Modulus  
• Poisson's Ratio  
• Compressional Velocity (Vp)  
• Shear Velocity (Vs)  
• Unconfined Compressive Strength (UCS)  
• Lithology classification  


**Concept**

Rock elastic properties define how formations respond to stress.
Velocity is the inverse of sonic slowness.  
Lower slowness indicates faster and stiffer formations.

• High velocity → competent rock  
• Low velocity → soft or weak rock


**UCS Models**

• Horsrud correlation  
• McNally correlation  
• Bradford correlation  


**Applications**

• Rock strength evaluation  
• Sand production risk  
• Wellbore stability  

""")

    st.divider()

    # ============================================================
    # STRESS & PORE PRESSURE
    # ============================================================

    st.markdown("## 🌋 Stress & Pore Pressure")

    st.markdown("### Vertical Stress")

    st.latex(
        r"S_v = \int \rho g dz"
    )

    st.markdown("""

**Concept**

Vertical stress represents the weight of overburden formations.


**Parameters**

| Symbol | Description |
|---|---|
| Sv | Vertical stress |
| ρ | Density |
| g | Gravity |
| z | Depth |

""")

    st.markdown("### Pore Pressure – Eaton Sonic")

    st.latex(
        r"P_p = S_v - (S_v - P_h)\left(\frac{DT_n}{DT}\right)^n"
    )

    st.markdown("""

**Supported Methods**

• Eaton Sonic  
• Eaton Resistivity  
• Eaton Density  
• Bowers  
• Hybrid


**Parameters**

| Symbol | Description |
|---|---|
| Pp | Pore pressure |
| Sv | Vertical stress |
| Ph | Hydrostatic pressure |
| DT | Measured sonic |
| DTn | Normal sonic |
| n | Eaton exponent |


**Applications**

• Overpressure detection  
• Kick prevention  
• Mud weight design  

""")

    st.markdown("### Horizontal Stress")

    st.latex(
        r"S_{hmin} = \frac{\nu}{1-\nu}(S_v - P_p) + P_p"
    )

    st.markdown("""

Maximum horizontal stress is estimated using frictional equilibrium
(Zoback model).


**Applications**

• Fracture prediction  
• Stress regime analysis  

""")

    st.divider()

    # ============================================================
    # MUD WINDOW
    # ============================================================

    st.markdown("## 🪟 Mud Window")

    st.latex(
        r"P_{pore} < P_{mud} < P_{fracture}"
    )

    st.markdown("""

Defines safe drilling pressure range.


**Lower Limit**

Prevent influx


**Upper Limit**

Prevent formation fracture


**Outputs**

• Mud weight in SG  
• Mud weight in ppg  


**Applications**

• Safe drilling design  
• Kick prevention  
• Loss circulation prevention  

""")

    st.divider()

    # ============================================================
    # STRESS POLYGON
    # ============================================================

    st.markdown("## 📐 Stress Polygon")

    st.markdown("""

Visual representation of stress state.


Displays:

• Sv  
• Shmin  
• SHmax  


Used to determine stress regime:

• Normal fault  
• Strike-slip  
• Reverse fault  


**Applications**

• Regional stress analysis  
• Fault evaluation  

""")

    st.divider()

    # ============================================================
    # FAILURE ANALYSIS
    # ============================================================

    st.markdown("## ⚖️ Failure Analysis")

    st.latex(
        r"P_{breakout} = 3S_{hmin} - S_{Hmax} - P_p - UCS"
    )

    st.markdown("""

Predict wellbore failure pressure.

**Parameters**

| Symbol | Description | Unit |
|---|---|---|
| Pbreakout | Breakout pressure | MPa or psi |
| Shmin | Minimum horizontal stress | MPa or psi |
| SHmax | Maximum horizontal stress | MPa or psi |
| Pp | Pore pressure | MPa or psi |
| UCS | Unconfined compressive strength | MPa or psi |

**Concept**

Breakout occurs when compressive stress exceeds rock strength.

If:

Mud Pressure < Breakout Pressure

→ Wellbore collapse may occur

Higher UCS and Shmin increase wellbore stability.

Includes:

• Breakout pressure  
• Collapse pressure  
• Tensile failure pressure  


**Applications**

• Wellbore stability design  
• Mud weight optimization  

""")

    st.divider()

    # ============================================================
    # MACHINE LEARNING
    # ============================================================

    st.markdown("## 🧠 Machine Learning Prediction")

    st.markdown("""

Predict missing logs using Random Forest.


**Capabilities**

• Predict missing rock properties  
• Predict missing stress logs  
• Improve data completeness  


**Requirements**

• Good log quality  
• Sufficient data coverage  

""")

    st.divider()

    # ============================================================
    # OUTPUT SUMMARY
    # ============================================================

    st.markdown("## Outputs Summary")

    st.markdown("""

Computed parameters:

• Young's Modulus  
• Poisson's Ratio  
• UCS  
• Vertical Stress  
• Pore Pressure  
• Minimum Horizontal Stress  
• Maximum Horizontal Stress  
• Mud Window  
• Failure Pressure  

""")

    st.divider()

    # ============================================================
    # APPLICATIONS
    # ============================================================

    st.markdown("## Applications")

    st.markdown("""

Supports:

• Well planning  
• Drilling engineering  
• Mud weight design  
• Wellbore stability  
• Reservoir geomechanics  
• Sand production analysis  

""")

    st.divider()

    # ============================================================
    # WARNING
    # ============================================================

    st.warning("""

⚠️ Important Notes

• Results are first-pass estimates  

• Log quality significantly affects accuracy  

• Calibration with core and field data is strongly recommended  


Incorrect mud weight may cause:

• Blowout  

• Well collapse  

• Formation fracture  

""")

    st.info("""

This module provides professional geomechanics capability comparable to:

• Petrel Geomechanics  
• JewelSuite  
• DecisionSpace  

""")
