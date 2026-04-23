import streamlit as st

# utils/help/help_avo.py

def help_avo():

    st.subheader("📈 AVO Analysis Module")

    st.markdown("""
    ### Purpose

    Analyze amplitude variation with offset or angle.

    Used for fluid and lithology prediction.

    """)

    st.markdown("""
    ### Supported Methods

    • Shuey Approximation  
    • Aki-Richards  
    • Fatti  
    • Smith-Gidlow Fluid Factor  
    • Zoeppritz  

    """)

    st.markdown("""
    ### Key Outputs

    • Intercept (A)  
    • Gradient (B)  
    • Curvature (C)  
    • Fluid Factor  
    • AVO Class  

    """)

    st.markdown("""
    ### AVO Classes

    Class I → Hard sand  
    Class II → Near zero contrast  
    Class III → Gas sand  
    Class IV → Soft sand  

    """)

    st.markdown("""
    ### Applications

    • Gas detection  
    • Fluid discrimination  
    • Reservoir characterization  
    • Elastic inversion  

    """)

    st.markdown("""
    ### Core Equation (Shuey)

    R(θ) = A + B sin²θ + C sin⁴θ

    """)

    st.warning("AVO interpretation requires angle gathers, not post-stack data.")
