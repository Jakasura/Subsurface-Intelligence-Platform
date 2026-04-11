import streamlit as st

def init_state():
    if "horizon_seeds" not in st.session_state:
        st.session_state.horizon_seeds = []

    if "horizon_surface" not in st.session_state:
        st.session_state.horizon_surface = None


def add_seed(inline, xline, time):
    st.session_state.horizon_seeds.append((inline, xline, time))


def set_surface(surface):
    st.session_state.horizon_surface = surface