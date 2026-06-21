import streamlit as st
import numpy as np
import plotly.graph_objects as go
import pandas as pd

from .seismic_helpers.seismic_io import load_seismic_file
from .seismic_helpers.seismic_viewer import (
    interactive_2d_viewer, 
    interactive_3d_viewer,
)

from .seismic_helpers.seismic_upload import render_segy_upload_tab
from .seismic_helpers.seismic_spectrum_ui import render_spectrum_tab
from .attribute_new.seismic_attribute_ui import render_seismic_attribute_tab
from .avo_helpers.avo_ui import render_avo_tab
from .geobody_new.geobody_ui import render_geobody_ui
from .horizon.render_horizon_picking import render_horizon_picking

from .seismic_helpers.seismic_wavelet import render_wavelet_tab
from .seismic_helpers.seismic_welltie import render_welltie_tab

from .spectral.ui.spectral_tab import render_spectral_tab
from .rgb_blend.render_rgb_blend_tab import render_rgb_blend_tab
from .rgt.render_rgt import render_rgt_tab

# =====================================================
# SEISMIC TAB
# =====================================================
def render_seismic_tab():

    # =============================
    # SESSION STATE INIT
    # =============================

    if "attr_result" not in st.session_state:
        st.session_state.attr_result = None

    if "attr_segy_path" not in st.session_state:
        st.session_state.attr_segy_path = None

    if "attr_segy_default" not in st.session_state:
        st.session_state.attr_segy_default = "Seismic_Attribute_Volume.sgy"

    tab_view, tab_spec, tab_attr, tab_wavelet, tab_spectral, tab_rgb, tab_rgt, tab_geobody = st.tabs([
        "📊 Seismic Viewer",
        "🎵 Frequency Spectrum",
        "🧠 Seismic Attribute",
        "🌊 Wavelet Extraction",
        "🌈 Spectral Decomposition",
        "🎨 RGB Blend",
        "🕒 Horizon RGT",
        "🧊 Geobody Extraction"
    ])

    # =================================================
    # TAB 1 — SEISMIC VIEWER
    # =================================================
    with tab_view:
        st.subheader("Seismic Viewer")

        cube_2d = st.session_state.get("seismic_cube_2d", None)
        cube_3d = st.session_state.get("seismic_cube_3d", None)
        header_3d = st.session_state.get("seismic_header", {})
        horizon_2d_data = st.session_state.get(
            "horizon_2d_data",
            {}
        )

        horizon_3d_data = st.session_state.get(
            "horizon_3d_data",
            {}
        )


        if cube_2d is None and cube_3d is None:
            st.info("📂 Please load seismic cube first to use Seismic Viewer")
            st.markdown("""
            ### Available after loading seismic:

            • 2D Seismic Viewer  
            • 3D Seismic Viewer  
            • Inline Section  
            • Crossline Section  
            • Time Slice  
            
            ---
            """)
        else:
            view_2d, view_3d = st.tabs([
                "2D Seismic Viewer",
                "3D Seismic Viewer"
            ])

            with view_2d:
                st.subheader("2D Seismic Viewer")
                with st.expander("🗺️ Horizon Display", expanded=False):
                    visible_horizons_2d = st.multiselect(
                        "Visible 2D Horizons",
                        options=list(horizon_2d_data.keys()),
                        default=list(horizon_2d_data.keys()),
                        key="visible_horizons_2d"
                    )
                    visible_horizons_3d = st.multiselect(
                        "Visible 3D Horizons",
                        options=list(horizon_3d_data.keys()),
                        default=list(horizon_3d_data.keys()),
                        key="visible_horizons_3d"
                    )
                if cube_3d is not None:
                    # user bisa pilih inline/crossline/time slice
                    interactive_2d_viewer(cube_3d, header=header_3d, show_seismic_colorbar = True, key_prefix="seis_view2d_3d")
                elif cube_2d is not None:
                    # langsung pakai 2D data
                    interactive_2d_viewer(cube_2d, header=None, key_prefix="seis_view2d_2d")

            with view_3d:
                st.subheader("3D Seismic Viewer")
                with st.expander("🗺️ Horizon Display", expanded=False):
                    visible_horizons_3d = st.multiselect(
                        "Visible 3D Horizons",
                        options=list(horizon_3d_data.keys()),
                        default=list(horizon_3d_data.keys()),
                        key="visible_horizons_3d_3dviewer"
                    )
                if cube_3d is not None:
                    interactive_3d_viewer(cube_3d, header=header_3d, key_prefix="seis_view3d")
                else:
                    st.warning("⚠️ 3D Viewer not available. Uploaded seismic is 2D line data.")

    # =================================================
    # TAB 2 — FREQUENCY SPECTRUM
    # =================================================
    with tab_spec:
        render_spectrum_tab()

    # =================================================
    # TAB 3 — ATTRIBUTE
    # =================================================
    with tab_attr:
        render_seismic_attribute_tab()


    # =================================================
    # TAB 4 — WAVELET
    # =================================================
    with tab_wavelet:
        st.subheader("Wavelet Extraction & Generation")
        cube = st.session_state.get("seismic_cube", None)
        if cube is None:
            st.info("📂 Please load seismic cube first to use Wavelet Extraction")
            st.markdown("""
            ### Available after loading seismic:
            
            • Statistical Wavelet  
            • Wavelet from Trace  
            • Wavelet Visualization 
            
            ---
            """)
            
        else:
            header = st.session_state.get("seismic_header", {})
            inline_numbers = st.session_state.get("inline_numbers", header.get("inlines", list(range(cube.shape[0]))))
            crossline_numbers = st.session_state.get("xline_numbers", header.get("crosslines", list(range(cube.shape[1]))))
            n_il, n_xl, n_t = cube.shape
            dt_ms = st.session_state.get("sample_interval_ms", 4.0)
            dt = dt_ms / 1000.0
            gather = cube[n_il // 2, :, :]
            render_wavelet_tab(gather=gather, cube=cube, dt=dt, inline_numbers=inline_numbers, crossline_numbers=crossline_numbers)


    # =================================================
    # TAB 4 — WELL TIE
    # =================================================
    # with tab_welltie:
    #     st.subheader("Well Tie & Synthetic")

    #     cube = st.session_state.get("seismic_cube", None)
    #     dt = st.session_state.get("sample_interval_ms", 4.0) / 1000.0
    #     if cube is None:
    #         st.info("📂 Please load seismic cube first to use Well Tie")
    #         st.markdown("""
    #         ### Available after loading seismic:
            
    #         • Synthetic Seismogram  
    #         • Wavelet Tie  
    #         • Well Correlation  
            
    #         ---
    #         """)
            
    #     else:
    #         il = cube.shape[0] // 2
    #         xl = cube.shape[1] // 2
    #         trace = cube[il, xl, :]
    #         depth = np.arange(len(trace)) * dt
    #         vp = np.ones(len(trace)) * 3000
    #         rho = np.ones(len(trace)) * 2.3
    #         wavelet = np.exp(-np.linspace(-1, 1, 128)**2)
    #         render_welltie_tab(seismic_trace=trace, depth=depth, vp=vp, rho=rho, wavelet=wavelet)


    # =================================================
    # TAB 6 — AVO
    # =================================================
    # with tab_avo:
    #     render_avo_tab()

    # =================================================
    # TAB 7 — SPECTRAL DECOMPOSITION
    # =================================================
    with tab_spectral:
        render_spectral_tab()

    with tab_rgb:
        render_rgb_blend_tab()

    with tab_rgt:
        render_rgt_tab()
    # =================================================
    # TAB 8 — GEOBODY
    # =================================================
    with tab_geobody:
        render_geobody_ui()