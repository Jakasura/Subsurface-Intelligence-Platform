# modules/help_formula.py

import streamlit as st
import pandas as pd

from .help_petrophysics import help_petrophysics
from .help_log_display import help_log_display
from .help_seismic import help_seismic
from .help_avo import help_avo
from .help_trajectory import help_trajectory
from .help_avo import help_avo
from .help_welltie import help_welltie
from .help_geomechanics import help_geomechanics
from .help_rock_physics import help_rock_physics


# ======================================================
# UI HELPERS
# ======================================================
def section(title):
    st.markdown(f"### {title}")


def param_table(data):
    st.dataframe(pd.DataFrame(data), use_container_width=True)


def note(text):
    st.markdown(f"> {text}")


# ======================================================
# MAIN
# ======================================================
def render_help_formula():

    st.header("📖 Methods & Equations")

    st.markdown("""
    <div style="font-size:18px; color:#64748b;">
        Reference section for subsurface analysis methods and equations used in this platform,
        including petrophysics, rock physics, geomechanics, seismic interpretation, AVO, and well tie.
        Provides physical meaning, parameters, assumptions, limitations, and practical guidance.
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    module = st.selectbox(
        "Select Module:",
        [
            "Log Display",
            "Petrophysics",
            "Rock Physics",
            "Trajectory",
            "Seismic",
            "Well Tie",
            "AVO",
            "Geomechanics",
        ]
    )

    st.divider()

    if module == "Log Display":
        help_log_display()

    elif module == "Petrophysics":
        help_petrophysics()

    elif module == "Rock Physics":
        help_rock_physics()

    elif module == "Trajectory":
        help_trajectory()

    elif module == "Seismic":
        help_seismic()

    elif module == "Wavelet":
        help_wavelet()

    elif module == "Well Tie":
        help_welltie()

    elif module == "AVO":
        help_avo()

    elif module == "Geomechanics":
        help_geomechanics()

