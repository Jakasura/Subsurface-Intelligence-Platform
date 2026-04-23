import streamlit as st


def help_log_display():

    st.subheader("📊 Well Log Display Module")

    st.markdown("""
    ### Purpose

    Display well log data versus depth using professional multi-track visualization.

    This module provides flexible and publication-quality log plotting for interpretation,
    quality control, and reservoir evaluation.

    """)


    st.markdown("""
    ### Key Features

    **Multi-Track Layout**

    • Display multiple tracks side-by-side  
    • Each track supports multiple curves  
    • Independent scaling per curve  

    **Professional Curve Header**

    • Curve name and unit display  
    • Linear or logarithmic scale  
    • Scale direction control  
    • Track title customization  

    **Flexible Depth Control**

    • Automatic full depth display  
    • Manual depth interval selection  
    • Depth axis reversal (standard industry format)  

    **Advanced Curve Styling**

    • Line, marker, and label display  
    • Custom colors and line styles  
    • Adjustable marker shapes and sizes  
    • Precision value labeling  

    **Zonation Panel**

    • Define geological zones  
    • Color-coded intervals  
    • Editable zone table  
    • Full-track zone visualization  

    **Curve Shading / Fill**

    • Fill between two curves  
    • Fill to baseline  
    • Fill to track boundary  
    • Adjustable transparency  

    """)


    st.markdown("""
    ### Applications

    This module is used for:

    • Formation evaluation  
    • Reservoir identification  
    • Log quality control  
    • Lithology interpretation  
    • Fluid identification  
    • Net pay determination  
    • Geological correlation  

    """)


    st.markdown("""
    ### Supported Log Types

    Examples include:

    • Gamma Ray (GR)  
    • Resistivity (RT, LLD, LLS, MSFL)  
    • Density (RHOB)  
    • Neutron Porosity (NPHI)  
    • Sonic (DT)  
    • Caliper (CALI)  
    • Photoelectric (PEF)  
    • Any custom log  

    """)


    st.markdown("""
    ### Display Standards

    The module follows industry-standard log display conventions:

    • Depth increases downward  
    • Independent track scaling  
    • Logarithmic resistivity scaling  
    • Multi-track interpretation layout  

    """)


    st.markdown("""
    ### Interpretation Notes

    Proper log visualization is essential for:

    • Accurate petrophysical analysis  
    • Lithology discrimination  
    • Reservoir characterization  
    • Integration with seismic and geomechanics  

    """)


    st.warning("""
    ⚠️ Important Notes:

    • Incorrect scaling may lead to interpretation errors  
    • Always verify curve units and depth reference  
    • Log quality control should be performed before interpretation  
    • Log display is a visualization tool — interpretation requires professional judgment  

    """)


    st.info("This module provides professional-grade log visualization comparable to industry subsurface software.")
