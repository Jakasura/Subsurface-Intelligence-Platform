# modules/log_display/main.py

import streamlit as st
from modules.log_display.core.state_manager import build_config_from_ui
from modules.log_display.ui.track_ui import render_track_ui
from modules.log_display.renderers.figure_builder import build_log_figure
from modules.log_display.core.depth_engine import build_depth_model


def render_log_display(df, las):
    """
    Render the full well log display using existing DataFrame (df) and LAS object (las)
    """

    # =========================
    # Streamlit Page Config
    # =========================
    st.set_page_config(
        page_title="Subsurface Intelligence Platform",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # build depth model
    depth_col_candidates = ["DEPTH", "DEPT", "MD", "TVD"]

    depth_col = None
    for c in depth_col_candidates:
        if c in df.columns:
            depth_col = c
            break

    # jika depth ada sebagai index
    if depth_col is None:
        depth_values = df.index.tolist()
    else:
        depth_values = df[depth_col].tolist()

    depth_model = build_depth_model(depth_values)

    # =========================
    # 1️⃣ Track UI
    # =========================
    tracks_ui = render_track_ui(df)
    
    # =========================
    # 6️⃣ Build config
    # =========================
    config = build_config_from_ui(st.session_state, df)

    # =========================
    # 7️⃣ Build Figure
    # =========================
    fig = build_log_figure(config, df)

    st.session_state["current_fig"] = fig
    st.session_state["config"] = config
    st.session_state["df"] = df
    st.plotly_chart(fig, use_container_width=True)