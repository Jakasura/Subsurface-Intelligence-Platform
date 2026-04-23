# utils/help/help_wavelet.py

import streamlit as st


def help_wavelet():

    st.subheader("🌊 Wavelet Extraction Module")

    st.markdown("""
    ### Purpose

    Extract and analyze seismic wavelets.

    Wavelets represent the seismic source signature used in seismic interpretation.

    """)

    st.markdown("""
    ### Methods Available

    • Statistical extraction  
    • Well-based extraction  
    • Constant phase wavelet  
    • Ricker wavelet  

    """)

    st.markdown("""
    ### Key Outputs

    • Wavelet shape  
    • Frequency spectrum  
    • Phase  
    • Amplitude spectrum  

    """)

    st.markdown("""
    ### Applications

    • Synthetic seismogram generation  
    • Well tie  
    • Seismic inversion  
    • Resolution analysis  

    """)

    st.markdown("""
    ### Important Concepts

    **Zero Phase Wavelet**
    Peak aligned with reflector.

    **Minimum Phase Wavelet**
    Physically realistic wavelet.

    **Frequency Bandwidth**
    Controls resolution.

    """)

    st.warning("Incorrect wavelet estimation leads to poor well tie and inversion results.")
