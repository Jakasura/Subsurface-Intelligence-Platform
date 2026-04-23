import streamlit as st
from .step_spectrogram import step_spectrogram
from .step_frequency_build import step_frequency_build

def render_guided_stft(cube, dt, config, header):

    import streamlit as st

    st.subheader("🧠 Guided STFT Workflow")

    tabs = st.tabs([
        "📊 Event & Spectrogram",
        "🚀 Frequency & Volume",
    ])

    tab1, tab2 = tabs

    # -----------------------------
    # STEP 1 — EVENT PICKING
    # -----------------------------
    with tab1:
        step_spectrogram(cube, dt, config)

    # -----------------------------
    # STEP 3 — FREQUENCY SELECTION
    # -----------------------------
    with tab2:
        step_frequency_build(cube, dt, config, header)