# core/session_state.py

import streamlit as st
from typing import Dict, Any

# =========================================================
# SESSION STATE UTILITIES
# =========================================================

def get_state(key: str, default=None):
    """
    Safe getter for Streamlit session_state.
    """
    if key not in st.session_state:
        return default
    return st.session_state[key]


def set_state(key: str, value) -> None:
    """
    Safe setter for Streamlit session_state.
    """
    st.session_state[key] = value


def init_state(defaults: Dict[str, Any]) -> None:
    """
    Initialize multiple session_state keys safely.
    """
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value