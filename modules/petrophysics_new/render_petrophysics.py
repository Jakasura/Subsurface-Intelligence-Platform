import streamlit as st
import pandas as pd

from modules.petrophysics_new.render_vsh_tab import render_vsh_tab
from modules.petrophysics_new.render_porosity_tab import render_porosity_tab
from modules.petrophysics_new.render_sw_tab import render_sw_tab
from modules.petrophysics_new.render_perm_tab import render_perm_tab
from modules.petrophysics_new.render_custom_tab import render_custom_tab
from modules.petrophysics_new.render_ml_tab import render_ml_tab
from modules.petrophysics_new.reservoir_eval.render_reservoir_eval_tab import render_reservoir_eval_tab

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    init_state,
    has_las_data,
    debug_panel,
    get_df,
)

def render_petrophysics():
    init_state()

    if not has_las_data():
        st.info("⬅️ Upload LAS first")
        return

    # ===============================
    # GLOBAL DF (OPTIONAL DEBUG)
    # ===============================
    df = get_df(copy=False)

    # ===============================
    # MAIN TABS
    # ===============================
    tab_names = [
        "Shale Volume",
        "Porosity",
        "Water Saturation",
        "Permeability",
        "Reservoir Evaluation",
        "Custom Workspace",
        "Machine Learning"
    ]

    tabs = st.tabs(tab_names)

    # ===============================
    # SHALe VOLUME
    # ===============================
    with tabs[0]:
        render_vsh_tab()

    # ===============================
    # POROSITY
    # ===============================
    with tabs[1]:
        render_porosity_tab()

    # ===============================
    # WATER SATURATION
    # ===============================
    with tabs[2]:
        render_sw_tab()

    # ===============================
    # PERMEABILITY
    # ===============================
    with tabs[3]:
        render_perm_tab()

    # ===============================
    # RESERVOIR EVALUATION
    # ===============================
    with tabs[4]:
        render_reservoir_eval_tab()

    # ===============================
    # CUSTOM FORMULA
    # ===============================
    with tabs[5]:
        render_custom_tab()

    # ===============================
    # MACHINE LEARNING
    # ===============================
    with tabs[6]:
        render_ml_tab()

    # ===============================
    # OPTIONAL DEBUG PANEL
    # ===============================
    # with st.expander("🐞 Debug State Manager"):
    #    debug_panel(location="main")
