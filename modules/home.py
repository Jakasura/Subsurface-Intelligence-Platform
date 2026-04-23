import streamlit as st

def render_home(show_start_button=False):

    # ======================================================
    # HERO SECTION
    # ======================================================
    st.markdown("""
    <div style="text-align:center;">
        <h1>Subsurface Intelligence Platform</h1>
        <p style="color:#94a3b8; max-width:900px; margin:auto; font-size:16px;">
            Integrated subsurface platform for petrophysics, rock physics,
            geomechanics, seismic interpretation, and machine learning analytics.
        </p>
        <p style="color:#94a3b8; font-size:14px; margin-top:20px;">
            Coded by Jakasura Leandro Tarigan
        </p>
        <p style="color:#888; font-size:13px; margin-top:4px;">
            Version: 5.0.0
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # START BUTTON STYLES
    
    st.markdown("""
    <style>

    /* START BUTTON ONLY */
    div[data-testid="stButton"] button[kind="primary"] {
        background: linear-gradient(135deg,#d946ef,#8b5cf6) !important;
        color: white !important;
        font-size:30px !important;
        font-weight:600 !important;
        padding:14px 28px !important;
        border-radius:14px !important;
        border: none !important;
        box-shadow: 0 6px 18px rgba(139,92,246,0.35) !important;
        transition: all 0.25s ease !important;
    }

    /* hover */
    div[data-testid="stButton"] button[kind="primary"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 30px rgba(139,92,246,0.55) !important;
        background: linear-gradient(135deg,#8b5cf6,#d946ef) !important;
    }
    /* click */
    div[data-testid="stButton"] button[kind="primary"]:active {
        transform: scale(0.97);
    }

    </style>
    """, unsafe_allow_html=True)

    # START BUTTON
    if show_start_button:
        c1, c2, c3 = st.columns([2,2,2])
        with c2:
            if st.button(
                "🚀 Start Your Journey!",
                use_container_width=True,
                type="primary"
            ):
                st.session_state.journey_started = True
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("<hr>", unsafe_allow_html=True)

    # ======================================================
    # CORE FEATURES
    # ======================================================
    c1, c2, c3, c4, c5, c6, c7, c8 = st.columns(8)

    with c1:
        st.markdown("""
        <div class="feature-card">
            <h4>LOG DISPLAY</h4>
            <p>Interactive multi-track well log visualization</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="feature-card">
            <h4>PETROPHYSICS</h4>
            <p>Vshale, porosity, saturation & permeability</p>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("""
        <div class="feature-card">
            <h4>ROCK PHYSICS</h4>
            <p>Elastic properties & fluid substitution</p>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        st.markdown("""
        <div class="feature-card">
            <h4>GEOMECHANICS</h4>
            <p>Rock strength, stress & pressure prediction</p>
        </div>
        """, unsafe_allow_html=True)

    with c5:
        st.markdown("""
        <div class="feature-card">
            <h4>CROSSPLOTS</h4>
            <p>ND template, Pickett & regression analysis</p>
        </div>
        """, unsafe_allow_html=True)

    with c6:
        st.markdown("""
        <div class="feature-card">
            <h4>MACHINE LEARNING</h4>
            <p>Prediction, clustering & pattern recognition</p>
        </div>
        """, unsafe_allow_html=True)

    with c7:
        st.markdown("""
        <div class="feature-card">
            <h4>EXPORT</h4>
            <p>Export curves & interpretation results</p>
        </div>
        """, unsafe_allow_html=True)

    with c8:
        st.markdown("""
        <div class="feature-card">
            <h4>SEISMIC</h4>
            <p>Visualization & seismic attribute analysis</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)

    # ======================================================
    # CALCULATION SUITE
    # ======================================================
    st.subheader("Calculation Suite")

    c1, c2, c3, c4, c5, c6 = st.columns(6)

    with c1:
        st.markdown("""
        **Shale Volume**
        - Linear  
        - Larionov (Tertiary)  
        - Larionov (Older Rocks)  
        - Clavier  
        - Steiber  
        """)

    with c2:
        st.markdown("""
        **Porosity**
        - Density Porosity  
        - Sonic Porosity (Wyllie)  
        - Neutron–Density  
        - Effective Porosity  
        """)

    with c3:
        st.markdown("""
        **Water Saturation**
        - Archie  
        - Simandoux  
        - Indonesian  
        - Dual Water  
        - Waxman–Smits  
        """)

    with c4:
        st.markdown("""
        **Permeability**
        - Timur  
        - Coates  
        - Wyllie–Rose  
        - SDR (NMR)  
        - Morris–Biggs  
        - Carman–Kozeny  
        - Lucia Rock Fabric  
        """)

    with c5:
        st.markdown("""
        **Rock Physics**
        - Acoustic Impedance (AI)  
        - Shear Impedance (SI)  
        - Vp/Vs ratio  
        - Poisson Ratio  
        - Bulk Modulus  
        - Shear Modulus  
        - Young's Modulus  
        - Gassmann Fluid Substitution  
        """)

    with c6:
        st.markdown("""
        **Geomechanics**
        - Young's modulus (static)  
        - Poisson ratio (static)  
        - UCS estimation  
        - Tensile strength  
        - Overburden stress (Sv)  
        - Minimum horizontal stress (Shmin)  
        - Pore pressure prediction  
        - Fracture gradient  
        """)

    st.markdown("<hr>", unsafe_allow_html=True)

    # ======================================================
    # ADVANCED ANALYTICS
    # ======================================================
    st.subheader("Advanced Analytics")

    c1, c2, c3, c4, c5, c6 = st.columns(6)

    with c1:
        st.markdown("""
        **Crossplot Intelligence**
        - Linear & polynomial regression  
        - Trendline visualization  
        - Continuous color mapping  
        - ND template overlay  
        """)

    with c2:
        st.markdown("""
        **Rock Physics Analysis**
        - Lithology discrimination  
        - Fluid substitution scenarios  
        - AI vs Vp/Vs diagnostics  
        - Elastic sensitivity study  
        """)

    with c3:
        st.markdown("""
        **Geomechanics Analysis**
        - Dynamic → static conversion  
        - Stress profiling
        - Fracture gradient  
        - Pore pressure prediction  
        - Mud window estimation  
        - Mechanical stratigraphy  
        """)

    with c4:
        st.markdown("""
        **Machine Learning**
        - Electrofacies clustering  
        - Porosity prediction  
        - Permeability prediction  
        - Lithology classification  
        - Anomaly detection  
        - Feature importance analysis  
        """)

    with c5:
        st.markdown("""
        **Well Context**
        - Trajectory visualization  
        - Depth filtering  
        - Multi-zone comparison  
        """)

    with c6:
        st.markdown("""
        **Seismic Integration**
        - Seismic visualization  
        - Attribute extraction  
        - Geobody detection  
        - Synthetic seismogram  
        - AI inversion prep (upcoming)
        - Well–seismic tie (Upcoming)  
        """)

    # ======================================================
    # FOOTER
    # ======================================================
    st.markdown("💡 **Suggestions / Feedback:** [Click here](https://forms.gle/1RJnrpLVMPbjPPkX8)")
    st.info("Disclaimer: This platform is for educational purposes only. Always consult with a qualified petrophysicist or geoscientist for critical subsurface decisions.")
