# lithology_editor.py
import streamlit as st
from utils.pattern_engine import get_pattern
from renderers.lithology_renderer import plot_lithology_track_pattern

def lithology_editor_pattern():
    st.markdown("### Lithology Editor")
    n_zones = st.number_input("Number of Lithology Zones", min_value=1, max_value=20, value=5)

    lithology_data = []
    for i in range(n_zones):
        st.markdown(f"**Zone {i+1}**")
        name = st.text_input(f"Zone Name {i+1}", key=f"lith_name_{i}")
        top = st.number_input(f"Top Depth {i+1}", key=f"lith_top_{i}")
        bottom = st.number_input(f"Bottom Depth {i+1}", key=f"lith_bottom_{i}")
        pattern = st.selectbox(f"Pattern {i+1}", list(get_pattern.keys()), key=f"lith_pattern_{i}")
        color = st.color_picker(f"Color {i+1}", "#cccccc", key=f"lith_color_{i}")

        lithology_data.append({
            "name": name,
            "top": top,
            "bottom": bottom,
            "pattern": pattern,
            "color": color
        })

    return lithology_data