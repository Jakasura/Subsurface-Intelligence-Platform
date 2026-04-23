# zonation_ui.py
import streamlit as st
import pandas as pd
from modules.log_display.core import session_state as ss  # <- gunakan utilitas

def render_zonation_ui(track_index, n_tracks=1):
    """
    Zonation UI per track, menggunakan session_state utilitas.
    Output: list of zones per track.
    """
    prefix = f"track{track_index}"
    
    # Inisialisasi default zones jika belum ada
    zones = ss.get_state(f"{prefix}_zones", default=[])
    
    def hex_to_rgba(hex_color, alpha=0.2):
        """Convert hex color to rgba string safely."""
        if not hex_color or not isinstance(hex_color, str):
            hex_color = "#888888"
        hex_color = hex_color.lstrip('#')
        if len(hex_color) != 6:
            hex_color = "888888"
        try:
            r, g, b = int(hex_color[0:2],16), int(hex_color[2:4],16), int(hex_color[4:6],16)
        except:
            r, g, b = 136, 136, 136
        return f"rgba({r},{g},{b},{alpha})"
    
    with st.expander(f"Zonation Track {track_index+1}", expanded=False):
        zone_action = st.selectbox(
            "Action",
            ["Add Zone", "Interactive Table"],
            key=f"{prefix}_zone_action"
        )
        
        # ================= Add Zone =================
        if zone_action == "Add Zone":
            z_top = st.number_input("Top Depth", value=0.0, key=f"{prefix}_zone_top_input")
            z_bottom = st.number_input("Bottom Depth", value=10.0, key=f"{prefix}_zone_bottom_input")
            z_label = st.text_input("Zone Label", "Zone", key=f"{prefix}_zone_label_input")
            z_color = st.color_picker("Zone Color", "#888888", key=f"{prefix}_zone_color_input")
            z_alpha = st.slider("Transparency", 0.0, 1.0, 0.2, step=0.05, key=f"{prefix}_zone_alpha_input")

            if st.button("Add Zone", key=f"{prefix}_zone_add_button"):
                zones.append({
                    "top": z_top,
                    "bottom": z_bottom,
                    "label": z_label,
                    "color": z_color,
                    "alpha": z_alpha
                })
                ss.set_state(f"{prefix}_zones", zones)

        # ================= Interactive Table =================
        elif zone_action == "Interactive Table":
            if zones:
                df_zones = pd.DataFrame(zones)
                for col, default in zip(["top","bottom","label","color","alpha"], [0,10,"Zone","#888888",0.2]):
                    if col not in df_zones.columns:
                        df_zones[col] = default
                    df_zones[col] = df_zones[col].fillna(default)
                
                edited_df = st.data_editor(
                    df_zones,
                    use_container_width=True,
                    num_rows="dynamic",
                    key=f"{prefix}_zones_editor"
                )
                zones = edited_df.to_dict("records")
                ss.set_state(f"{prefix}_zones", zones)
            else:
                st.info("No zones defined yet.")

    return zones