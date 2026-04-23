# utils/help/help_welltie.py

import streamlit as st


def help_welltie():

    st.subheader("🔗 Well-Seismic Tie Module")

    st.markdown("""
    ### Purpose

    Match well log data with seismic data.

    Ensures accurate depth-to-time relationship.

    """)

    st.markdown("""
    ### Key Workflow

    1. Load well logs  
    2. Generate synthetic seismogram  
    3. Extract wavelet  
    4. Align with seismic trace  
    5. Optimize match  

    """)

    st.markdown("""
    ### Key Outputs

    • Synthetic seismogram  
    • Correlation coefficient  
    • Time shift  
    • Stretch and squeeze  

    """)

    st.markdown("""
    ### Applications

    • Horizon interpretation  
    • Seismic inversion  
    • Reservoir characterization  

    """)

    st.markdown("""
    ### Key Concepts

    **Synthetic Seismogram**

    Convolution of reflectivity and wavelet.

    **Correlation**

    Measure of match quality.

    """)

    st.warning("Incorrect well tie causes interpretation errors.")
