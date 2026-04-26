import streamlit as st

from modules.reservoir.ui.volumetrics_ui import render_volumetrics_ui
from modules.reservoir.ui.montecarlo_ui import render_montecarlo_ui
from modules.reservoir.ui.visualization_ui import render_visualization_ui
from modules.reservoir.ui.dca_ui import render_dca_ui
from modules.reservoir.ui.economics_ui import render_economics_ui
from modules.reservoir.ui.export_ui import render_export_ui


def render_reservoir():

    tabs = st.tabs([
        "Monte Carlo",
        "Visualization & Sensitivity",
        "Volumetrics",
        "DCA Forecast",
        "Economics",
        "Export"
    ])

    with tabs[0]:
        render_montecarlo_ui()

    with tabs[1]:
        df = st.session_state.get("mc_df")
        render_visualization_ui(df)

    with tabs[2]:
        render_volumetrics_ui()

    with tabs[3]:
        render_dca_ui()

    with tabs[4]:
        render_economics_ui()

    with tabs[5]:
        render_export_ui()