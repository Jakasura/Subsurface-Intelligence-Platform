import streamlit as st
from datetime import datetime
from utils.state_manager import get_meta

from typing import List, Dict, Any
from .curve_ui import render_curve_ui
from .lithology_calc_ui import render_lithology_calc_ui
from .lithology_manual_ui import render_lithology_manual_ui
from .depth_window_ui import render_depth_window_ui
from modules.log_display.export.render_export_ui import render_export_ui

MAX_TRACKS = 6

def render_track_ui(df) -> List[Dict[str, Any]]:
    # =====================================================
    # 🔥 MODE SELECTOR (NEW)
    # =====================================================
    mode = st.selectbox(
        "Display Mode",
        ["Custom", "Triple Combo"],
        key="display_mode"
    )

    # =====================================================
    # 📤 EXPORT PANEL (IMPROVED + FULL DEPTH ZIP)
    # =====================================================
    render_export_ui()

    # =====================================================
    # 🔵 MODE: TRIPLE COMBO (SINGLE TEMPLATE)
    # =====================================================
    if mode == "Triple Combo":
        from .triple_combo_ui import render_triple_combo_ui

        with st.expander("🧪 Triple Combo Template", expanded=True):
            track_dict = st.session_state.get("triple_combo_track", {})

            track_name = st.text_input(
                "Track Name",
                value=track_dict.get("name", "Triple Combo"),
                key="tc_name"
            )

            header_size = st.slider(
                "Header Size",
                10, 28,
                value=track_dict.get("header_size", 16),
                key="tc_header_size"
            )

            header_color = st.color_picker(
                "Header Color",
                value=track_dict.get("header_color", "#FFFFFF"),
                key="tc_header_color"
            )
            sync_hover = st.checkbox(
                "🔗 Sync Hover (All Tracks)",
                value=track_dict.get("sync_hover", True),
                key="tc_sync_hover"
            )

            track_dict["sync_hover"] = sync_hover
            depth_window_cfg = render_depth_window_ui(df.index.values, prefix="log_display")

            st.session_state["window_enabled"] = depth_window_cfg["enabled"]
            st.session_state["window_size"] = depth_window_cfg["size"]
            st.session_state["window_top"] = depth_window_cfg["top"]

            track1_cfg, track2_cfg, track3_cfg = render_triple_combo_ui(df, track_index=0)
            width_val = track_dict.get("width", 1.0)
            track_dict.update({
                "type": "triple_combo",
                "name": track_name,
                "width": width_val,
                "header_size": header_size,
                "header_color": header_color,
                "triple_combo": {
                    "track1": track1_cfg,
                    "track2": track2_cfg,
                    "track3": track3_cfg
                }
            })
            st.session_state["triple_combo_track"] = track_dict
            st.session_state["tracks_ui"] = [track_dict]

            return [track_dict]
            
            
    # =====================================================
    # 🟢 MODE: CUSTOM (MULTI TRACK)
    # =====================================================
    elif mode == "Custom":
        with st.expander("🛠️ Custom Track Builder", expanded=True):
            sync_hover = st.checkbox(
                "🔗 Sync Hover (All Curves)",
                value=st.session_state.get("sync_hover_global", False),
                key="sync_hover_global"
            )
            n_tracks = st.slider("Number of Tracks", 1, MAX_TRACKS, 1)
            depth_window_cfg = render_depth_window_ui(df.index.values, prefix="main")
            
            st.session_state["window_enabled"] = depth_window_cfg["enabled"]
            st.session_state["window_size"] = depth_window_cfg["size"]
            st.session_state["window_top"] = depth_window_cfg["top"]
            
            if "tracks_ui" not in st.session_state:
                st.session_state["tracks_ui"] = [{} for _ in range(n_tracks)]
            else:
                while len(st.session_state["tracks_ui"]) < n_tracks:
                    st.session_state["tracks_ui"].append({})
                if len(st.session_state["tracks_ui"]) > n_tracks:
                    st.session_state["tracks_ui"] = st.session_state["tracks_ui"][:n_tracks]

            for t in range(n_tracks):
                with st.expander(f"Track {t+1}", expanded=True):

                    if "tracks_ui" not in st.session_state:
                        st.session_state["tracks_ui"] = [{} for _ in range(n_tracks)]

                    track_dict = st.session_state["tracks_ui"][t]
                    track_dict["sync_hover"] = sync_hover

                    track_type = st.selectbox(
                        "Track Type",
                        ["None", "Curve", "Lithology", "Image", "NMR"],
                        index=0 if track_dict.get("type", "none") == "none" else 1,
                        key=f"type_{t}"
                    )
                    track_type_lower = track_type.lower()
                    track_name = st.text_input(
                        "Track Name",
                        value=track_dict.get("name", f"Track {t+1}"),
                        key=f"name_{t}"
                    )

                    header_size = st.slider(
                        "Header Size",
                        10, 28,
                        value=track_dict.get("header_size", 16),
                        key=f"header_size_{t}"
                    )

                    header_color = st.color_picker(
                        "Header Color",
                        value=track_dict.get("header_color", "#FFFFFF"),
                        key=f"header_color_{t}"
                    )

                    # 🔥 GUARD UTAMA
                    if track_type_lower == "none":
                        track_dict.update({
                            "type": "none",
                            "name": track_name
                        })

                        st.session_state["tracks_ui"][t].update(track_dict)
                        continue

                    track_dict.update({
                        "type": track_type.lower(),
                        "name": track_name,
                        "header_size": header_size,
                        "header_color": header_color
                    })
                    if track_type == "Curve":
                        render_curve_ui(df=df, track_index=t)

                    # -------------------------------
                    # Bagian Lithology di track_ui.py
                    # -------------------------------
                    elif track_type == "Lithology":
                        # 🔹 Pilih Mode Lithology
                        lith_mode = st.radio(
                            "Lithology Mode",
                            ["Calculated", "Manual"],
                            index=0,
                            key=f"lith_mode_{t}"
                        )

                        if lith_mode == "Calculated":
                            # render_lithology_calc_ui tetap pakai df
                            lithology_cfg = render_lithology_calc_ui(df=df, track_index=t)
                        else:
                            # render_lithology_manual_ui TIDAK pakai df
                            lithology_cfg = render_lithology_manual_ui()

                        track_dict["lithology"] = lithology_cfg
                        track_dict["lithology_mode"] = lith_mode.lower()
                    

                    # -------------------------------
                    # IMAGE TRACK
                    # -------------------------------
                    elif track_type == "Image":
                        from modules.log_display.ui.image_track_ui import render_image_track_ui
                        track_dict = render_image_track_ui(track_dict, t)

                    # -------------------------------
                    # Bagian NMR di track_ui.py
                    # -------------------------------
                    elif track_type == "NMR":

                        from modules.log_display.ui.nmr_ui import render_nmr_ui

                        nmr_cfg = render_nmr_ui(df=df, track_index=t)

                        track_dict["type"] = "nmr"
                        track_dict["nmr"] = nmr_cfg

                    st.session_state["tracks_ui"][t].update(track_dict)

            return st.session_state["tracks_ui"]