import streamlit as st
from typing import Dict, Any

def render_nmr_ui(df, track_index: int) -> Dict[str, Any]:

    with st.expander("🧠 NMR Settings", expanded=True):

        t2_col = st.selectbox(
            "T2 Column",
            options=df.columns.tolist(),
            key=f"nmr_t2_{track_index}"
        )

        por_col = st.selectbox(
            "Porosity Column (optional)",
            options=["None"] + df.columns.tolist(),
            key=f"nmr_por_{track_index}"
        )

        log_scale = st.checkbox(
            "Log scale T2",
            value=True,
            key=f"nmr_log_{track_index}"
        )

        cutoff = st.slider(
            "T2 Cutoff (ms)",
            1.0, 100.0,
            value=33.0,
            key=f"nmr_cutoff_{track_index}"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            show_tcmr = st.checkbox("TCMR", value=True, key=f"tcmr_{track_index}")
        with col2:
            show_bvi = st.checkbox("BVI", value=True, key=f"bvi_{track_index}")
        with col3:
            show_ffi = st.checkbox("FFI", value=True, key=f"ffi_{track_index}")

        colormap = st.selectbox(
            "Colormap",
            ["viridis", "plasma", "jet", "gray"],
            key=f"nmr_cmap_{track_index}"
        )

    return {
        "nmr_t2_col": t2_col,
        "nmr_por_col": None if por_col == "None" else por_col,
        "nmr_log_scale": log_scale,
        "nmr_t2_cutoff": cutoff,
        "nmr_show_tcmr": show_tcmr,
        "nmr_show_bvi": show_bvi,
        "nmr_show_ffi": show_ffi,
        "nmr_colormap": colormap
    }