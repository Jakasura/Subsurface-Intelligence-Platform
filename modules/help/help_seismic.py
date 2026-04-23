import streamlit as st


def help_seismic():

    st.subheader("🌍 Seismic Interpretation Module")

    st.markdown("""
    ### Purpose

    Provide comprehensive tools for seismic visualization, analysis, and reservoir characterization.

    This module enables interpreters to load SEG-Y seismic data, visualize in 2D and 3D,
    extract attributes, analyze frequency content, perform wavelet extraction,
    well tie, and Amplitude Versus Offset (AVO) analysis.

    """)


    st.markdown("""
    ---
    ## 📂 SEG-Y Upload & Geometry

    Load seismic data in SEG-Y format and define cube geometry.

    **Features:**

    • SEG-Y file upload  
    • Trace header inspection  
    • Inline and crossline assignment  
    • Automatic cube construction  
    • Sampling interval detection  

    **Purpose:**

    Establish correct spatial and temporal reference for seismic interpretation.

    """)


    st.markdown("""
    ---
    ## 📊 Seismic Viewer

    Interactive visualization of seismic data.

    **Features:**

    • 2D seismic section display  
    • 3D seismic cube viewer  
    • Inline section visualization  
    • Crossline section visualization  
    • Time slice visualization  

    **Applications:**

    • Structural interpretation  
    • Fault identification  
    • Horizon tracking  
    • Stratigraphic analysis  

    """)


    st.markdown("""
    ---
    ## 🎵 Frequency Spectrum Analysis

    Analyze seismic frequency content and vertical resolution.

    **Features:**

    • Frequency spectrum computation  
    • Dominant frequency detection  
    • Spectral centroid  
    • RMS frequency  
    • Bandwidth estimation  
    • Vertical resolution calculation (λ/4)  
    • Overlay spectrum comparison  
    • Export spectrum data  

    **Applications:**

    • Resolution analysis  
    • Thin bed detectability  
    • Seismic quality control  
    • Wavelet characterization  

    """)


    st.markdown("""
    ---
    ## 🧠 Seismic Attributes

    Compute advanced seismic attributes for reservoir characterization.

    **Attribute Classes:**

    **Amplitude Attributes**

    • RMS Amplitude  
    • Reflection Intensity  
    • Gradient  

    **Complex Trace Attributes**

    • Envelope  
    • Instantaneous Phase  
    • Instantaneous Frequency  
    • Sweetness  
    • Quality Factor  

    **Dip and Azimuth**

    • Structural dip  
    • Azimuth orientation  

    **Edge Detection**

    • Semblance  
    • Chaos  
    • Curvature  

    **Applications:**

    • Reservoir delineation  
    • Fault detection  
    • Stratigraphic interpretation  
    • Fracture identification  

    """)


    st.markdown("""
    ---
    ## 🌊 Wavelet Extraction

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


    st.markdown("""
    ---
    ## 🪢 Well Tie & Synthetic Seismogram

    Integrate well log data with seismic data.

    **Features:**

    • Synthetic seismogram generation  
    • Wavelet convolution  
    • Well-to-seismic correlation  

    **Applications:**

    • Horizon calibration  
    • Depth-to-time conversion  
    • Reservoir identification  
    • Interpretation validation  

    """)


    st.markdown("""
    ---
    ## 📈 Amplitude Versus Offset (AVO) Analysis

    Analyze amplitude variation with offset or angle.

    **Features:**

    • AVO gather visualization  
    • AVO curve analysis  
    • Intercept (A) computation  
    • Gradient (B) computation  
    • Curvature (C) computation  
    • Rutherford-Williams AVO classification  
    • AVO crossplot  
    • Export AVO results  

    **Applications:**

    • Fluid identification  
    • Gas detection  
    • Lithology discrimination  
    • Reservoir characterization  

    """)


    st.markdown("""
    ---
    ## Supported Data

    • 2D seismic  
    • 3D seismic cube  
    • SEG-Y format  

    """)


    st.markdown("""
    ---
    ## Interpretation Workflow

    Typical workflow:

    1. Load seismic cube  
    2. Visualize seismic sections  
    3. Analyze frequency and resolution  
    4. Extract attributes  
    5. Perform well tie  
    6. Conduct AVO analysis  

    """)


    st.warning("""
    ⚠️ Important Notes:

    • Incorrect geometry assignment may cause spatial errors  
    • Frequency analysis depends on accurate sampling interval  
    • Attributes are sensitive to seismic quality  
    • AVO interpretation requires properly conditioned gathers  
    • Well tie requires accurate wavelet and log calibration  

    """)


    st.info("""
    This module provides professional-grade seismic interpretation tools comparable to industry software such as Petrel, Kingdom, and OpendTect.
    """)
