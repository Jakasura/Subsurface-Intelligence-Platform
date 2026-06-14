import streamlit as st
import numpy as np
import pandas as pd

from utils.state_manager import get_masked_df, require_las, merge_df


# IMPORT TABS
from modules.geomechanics_new.tab_rock_properties import render_rock_properties
from modules.geomechanics_new.tab_stress_pp_new import render_stress_pp
from modules.geomechanics_new.tab_mud_window import render_mud_window
from modules.geomechanics_new.tab_stress_polygon_adv import render_stress_polygon_tab
from modules.geomechanics_new.tab_failure_analysis import render_failure_analysis
from modules.geomechanics_new.tab_ml_prediction import render_ml_prediction


def render_geomechanics_up():

    if not require_las():
        st.error("No LAS data loaded")
        return

    df = get_masked_df()

    if df is None or df.empty:
        st.warning("Dataset kosong")
        return

    # =========================
    # TABS
    # =========================
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🧱 Rock Properties",
        "🌋 Stress & Pore Pressure",
        "🪟 Mud Window",
        "📐 Stress Polygon",
        "⚖️ Failure Analysis",
        "🧠 ML Prediction",
    ])

    with tab1:
        render_rock_properties()

    with tab2:
        render_stress_pp()

    with tab3:
        render_mud_window()

    with tab4:
        render_stress_polygon_tab()

    with tab5:
        render_failure_analysis()

    with tab6:
        render_ml_prediction()