import streamlit as st


def help_rock_physics():

    st.subheader("🪨 FRM / Rock Physics Module")

    # ============================================================
    # PURPOSE (NEW + OLD MERGED)
    # ============================================================
    st.markdown("""
    ### Purpose

    This module provides a complete framework for rock physics modeling,
    elastic property estimation, crossplot analysis, and derived reservoir properties.

    FRM (Forward Rock Physics Modeling) extends this into a full workflow to:

    • Transform well logs → elastic properties  
    • Generate rock physics attributes  
    • Perform facies & fluid classification  
    • Run forward modeling (synthetic seismic)  
    • Build ML-ready datasets  
    • Perform uncertainty & trend analysis  
    • Support reservoir characterization  

    It bridges well logs, rock physics models, and machine learning.
    """)

    st.divider()

    # ============================================================
    # 🧮 CURVE GENERATION (OLD + NEW MERGED)
    # ============================================================

    st.markdown("## 🧮 Curve Generation")

    st.markdown("""
    Generates fundamental rock physics and petrophysical curves from raw logs.
    """)

    # OLD CORE
    st.latex(r"V_p = \frac{1}{DT}")
    st.latex(r"V_s = f(V_p, \rho, \text{empirical model})")
    st.latex(r"\rho_{bulk} = \rho_{matrix}(1-\phi) + \rho_{fluid}\phi")

    # NEW FRM ATTRIBUTES
    st.latex(r"AI = V_p \cdot \rho")
    st.latex(r"SI = V_s \cdot \rho")
    st.latex(r"VP/VS = \frac{V_p}{V_s}")
    st.latex(r"PR = \frac{(Vp/Vs)^2 - 2}{2((Vp/Vs)^2 - 1)}")
    st.latex(r"MU = V_s^2 \cdot \rho")
    st.latex(r"\lambda\rho = (V_p^2 - 2V_s^2)\rho")
    st.latex(r"K = (V_p^2 - \frac{4}{3}V_s^2)\rho")
    st.latex(r"E = 2\mu(1+\nu)")

    st.markdown("""
    **Inputs**

    • Sonic log (DT)  
    • Density log (RHOB)  
    • VP / VS logs  
    • Porosity (optional)  
    • Fluid assumptions  

    **Processing Options**

    • NaN handling (forward / backward / interpolation)  
    • Safe division (avoid zero division)  
    • Overwrite control  

    **Outputs**

    • Vp, Vs, RHOB reconstructed  
    • Acoustic Impedance (AI)  
    • Shear Impedance (SI)  
    • VP/VS ratio  
    • Poisson’s Ratio  
    • Lambda-Rho  
    • Mu-Rho  
    • Bulk Modulus  
    • Young’s Modulus  

    **Concept**

    • High velocity → stiff rock  
    • High VP/VS → shale tendency  
    • High Lambda-Rho → fluid sensitivity  
    • High Mu-Rho → rigidity indicator  
    """)

    st.divider()

    # ============================================================
    # 📈 DISPLAY (OLD KEPT FULL)
    # ============================================================

    st.markdown("## 📈 Display")

    st.markdown("""
    Visualizes logs, computed curves, and elastic properties in track view.
    """)

    st.markdown("""
    **Capabilities**

    • Multi-track log display  
    • Overlay raw vs computed curves  
    • Depth alignment visualization  
    • QC of generated curves  

    **Applications**

    • Data QC  
    • Lithology interpretation  
    • Log consistency checking  
    """)

    st.divider()

    # ============================================================
    # 🔵 CROSSPLOT (OLD KEPT FULL)
    # ============================================================

    st.markdown("## 🔵 Crossplot Analysis")

    st.markdown("""
    Crossplotting is used to identify lithology, fluids, and rock behavior trends.
    """)

    st.latex(r"\nu = \frac{V_p^2 - 2V_s^2}{2(V_p^2 - V_s^2)}")
    st.latex(r"E = \rho V_s^2 \frac{3V_p^2 - 4V_s^2}{V_p^2 - V_s^2}")

    st.markdown("""
    **Common Crossplots**

    • Vp vs Vs  
    • AI vs Density  
    • Lambda-Rho vs Mu-Rho  
    • Poisson vs Young’s Modulus  

    **Outputs**

    • Lithology clusters  
    • Fluid sensitivity trends  
    • Facies separation  

    **Applications**

    • Sand/shale discrimination  
    • Fluid detection  
    • Reservoir characterization  
    """)

    st.divider()

    # ============================================================
    # ⚙️ ADVANCED ANALYSIS (OLD + NEW)
    # ============================================================

    st.markdown("## ⚙️ Advanced Analysis")

    st.markdown("""
    Advanced rock physics workflows and interpretation.
    """)

    st.markdown("""
    **Includes (Legacy + FRM)**

    • Elastic moduli modeling  
    • Rock physics templates (RPT)  
    • Velocity-porosity trends  
    • Effective medium modeling  
    • Facies classification (rule-based)  
    • Fluid prediction  
    • ML feature engineering  
    • Trend & correlation analysis  
    • Uncertainty estimation (bootstrap)  

    **Key Idea**

    Links rock texture, porosity, fluid content, and elastic response
    into predictive reservoir understanding.
    """)

    st.divider()

    # ============================================================
    # 🌍 MULTI-WELL (NEW)
    # ============================================================

    st.markdown("## 🌍 Multi-Well Batch Processing")

    st.markdown("""
    Run FRM calculations across multiple wells simultaneously.

    **Features**

    • Parallel multi-well processing  
    • Consistent FRM computation  
    • WELL_NAME tagging  
    • Field-scale comparison  

    **Outputs**

    • Combined dataset  
    • Standardized elastic attributes  

    **Use Case**

    • Reservoir heterogeneity analysis  
    • Field-scale rock physics study  
    """)

    st.divider()

    # ============================================================
    # 🔁 FORWARD MODELING (NEW)
    # ============================================================

    st.markdown("## 🔁 Forward Modeling / Synthetic Seismic")

    st.markdown("""
    Converts rock physics logs into seismic response.
    """)

    st.latex(r"AI = V_p \cdot \rho")
    st.latex(r"RC = \frac{AI_{i+1} - AI_i}{AI_{i+1} + AI_i}")

    st.markdown("""
    **Workflow**

    1. Compute elastic logs (AI, SI, VP/VS, PR)  
    2. Compute reflection coefficient (RC)  
    3. Convolve RC with wavelet  
    4. Generate synthetic seismic  

    **Wavelet**

    • Ricker wavelet  
    • Adjustable frequency (5–80 Hz)  
    • Adjustable length  

    **Outputs**

    • FRM_AI  
    • FRM_RC  
    • Synthetic seismic  

    **Applications**

    • Seismic tie  
    • Well-to-seismic calibration  
    • Stratigraphic interpretation  
    """)

    st.divider()

    # ============================================================
    # 📊 ANALYSIS MODULES (NEW)
    # ============================================================

    st.markdown("## 📊 Statistical & ML Modules")

    st.markdown("### 🔹 Uncertainty Estimation")

    st.markdown("""
    Bootstrap-based uncertainty estimation.

    • Resampling logs  
    • Mean distribution  
    • Confidence interval  
    """)

    st.markdown("### 🔹 Trend / Correlation Analysis")

    st.latex(r"r = corr(X, Y)")

    st.markdown("""
    • Correlation coefficient  
    • Scatter analysis  
    • Reservoir trend QC  
    """)

    st.markdown("### 🔹 ML Feature Engineering")

    st.markdown("""
    • Scaling numeric logs  
    • Encoding categorical data  
    • Cleaning duplicates  

    Outputs:
    • ML-ready dataset  
    • Encoded facies features  
    """)

    st.divider()

    # ============================================================
    # 🔄 WORKFLOW SUMMARY (MERGED)
    # ============================================================

    st.markdown("## 🔄 FRM Workflow Summary")

    st.markdown("""
    Typical workflow:

    1. Curve Generation  
    2. Elastic property computation  
    3. Crossplot analysis  
    4. Facies & fluid classification  
    5. Forward modeling (synthetic seismic)  
    6. Multi-well scaling  
    7. ML feature preparation  
    8. Uncertainty & trend analysis  
    9. Rock physics interpretation  
    10. Reservoir property generation  
    """)

    st.divider()

    # ============================================================
    # ⚠️ WARNINGS (MERGED CLEAN)
    # ============================================================

    st.warning("""
    ⚠️ Important Notes

    • Results depend strongly on log quality and calibration  
    • VP/VS ratios are sensitive to noise  
    • Empirical relationships vary by basin  
    • Synthetic seismic is an approximation (not full wave solver)  
    • Always validate with core and seismic data  
    • Misinterpretation may lead to wrong reservoir prediction  
    """)

    st.info("""
    This FRM module integrates:

    • Rock physics modeling  
    • Petrophysical interpretation  
    • Seismic forward modeling  
    • Machine learning workflows  

    Industry analogs:

    • HampsonRussell  
    • Schlumberger Techlog  
    • Petrel Rock Physics workflows  
    """)