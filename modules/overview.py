import streamlit as st

def render_overview():

    st.header("Subsurface Intelligence Platform – Overview & User Guide")

    st.markdown("""
    ### 1. Platform Purpose

    The **Subsurface Intelligence Platform** provides an integrated environment for
    visualization, analysis, and interpretation of subsurface data including:

    - Well logs
    - Rock physics properties
    - Geomechanical parameters
    - Seismic volumes & attributes
    - Machine learning predictions

    The platform unifies multiple subsurface workflows into a single interactive interface
    to accelerate interpretation and decision-making.
    
    It provides a fast, interactive, and unified environment to support subsurface
    interpretation workflows.
    """)


    st.markdown("""
    ### 2. Key Functions

    The platform enables users to:

    - Visualize multi-track well logs and derived petrophysical curves
    - Calculate reservoir properties (Vshale, porosity, saturation, permeability)
    - Estimate elastic rock properties (Vp, Vs, impedance, moduli)
    - Evaluate geomechanical parameters (stress, UCS, pore pressure)
    - Evaluate geomechanical properties and mud window
    - Generate crossplots for lithology and fluid interpretation
    - Apply machine learning for prediction and pattern recognition
    - Display seismic sections and extracted attributes
    - Integrate well and seismic interpretation workflows
    - View and analyze well trajectory data
    """)


    st.markdown("""
    ### 3. Data Input

    Supported input data includes:

    - LAS well log files
    - Seismic volumes (SEG-Y)
    - Well trajectory data (CSV)
    - Derived curves and interpretation outputs
    - ML-ready tabular datasets
    """)


    st.markdown("""
    ### 4. Analytical Capabilities

    The platform provides:

    **Petrophysics**
    - Shale volume estimation
    - Porosity calculation
    - Water saturation modeling
    - Permeability estimation

    **Rock Physics**
    - Acoustic & shear impedance
    - Elastic moduli (E, K, G)
    - Vp/Vs ratio analysis
    - Fluid substitution modeling

    **Geomechanics**
    - Dynamic-to-static property conversion
    - UCS estimation
    - Stress profiling
    - Fracture gradient prediction

    **Machine Learning**
    - Electrofacies clustering
    - Porosity & permeability prediction
    - Lithology classification
    - Feature importance evaluation

    **Seismic Interpretation**
    - Inline / crossline visualization
    - Attribute analysis
    - Synthetic seismogram preparation
    - Well–seismic integration (upcoming)
    """)


    st.markdown("""
    ### 5. Interactive Visualization

    The platform includes:

    - Multi-track well log display
    - Crossplots for lithology & fluid interpretation
    - Elastic property relationships
    - Trajectory visualization
    - Seismic section viewer
    - Attribute-based interpretation tools
    """)


    st.markdown("""
    ### 6. User Benefits

    The platform helps users to:

    - Integrate petrophysics, rock physics, geomechanics, and seismic in one workspace
    - Reduce dependency on multiple standalone software
    - Accelerate interpretation workflows
    - Improve reservoir characterization accuracy
    - Support drilling and development decision-making
    - Apply machine learning to enhance subsurface insights
    - Enhance decision-making efficiency
    """)


    st.markdown("""
    ### 7. Intended Users

    Designed for multidisciplinary subsurface teams:

    - Petrophysicists
    - Geophysicists
    - Geologists
    - Reservoir Engineers
    - Geomechanics Engineers
    - Drilling Engineers
    - Subsurface Data Scientists
    """)


    st.markdown("""
    ### 8. Disclaimer

    This platform is intended as an interpretation and analysis support tool.
    Results should be validated using domain expertise and calibrated data.

    Final technical decisions remain the responsibility of qualified professionals.
    """)
