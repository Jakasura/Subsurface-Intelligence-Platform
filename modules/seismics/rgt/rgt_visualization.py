import streamlit as st
import numpy as np

from .rgt_viewer import (
    render_rgt_2d_viewer,
    render_rgt_3d_rgt_horizons,
    render_rgt_3d_seismic_horizons
)
from utils.render_cards import render_cards
from .rgt_export import render_horizon_export_2d, render_horizon_export_3d

def render_rgt_viewer():

    seismic = st.session_state.get("seismic_cube_3d")
    rgt = st.session_state.get("rgt_volume")
    header = st.session_state.get("seismic_header")

    if seismic is None:
        st.warning("No seismic loaded")
        return

    if rgt is None:
        st.warning("Run RGT estimation first")
        return

    tab2d, tab3d = st.tabs(
        [
            "📈 2D Viewer",
            "🌐 3D Viewer"
        ]
    )

    with tab2d:


        render_rgt_2d_viewer(
            rgt,
            seismic,
            header
        )


        st.divider()


        render_horizon_export_2d(
            header
        )

    with tab3d:
        viewer_tab1, viewer_tab2 = st.tabs(
            [
                "🧭 RGT + Horizons",
                "🌊 Seismic + Horizons"
            ]
        )

        with viewer_tab1:

            render_rgt_3d_rgt_horizons(
                rgt,
                seismic,
                header
            )

        with viewer_tab2:

            render_rgt_3d_seismic_horizons(
                rgt,
                seismic,
                header
            )

            st.divider()

            render_horizon_export_3d(
                header
            )