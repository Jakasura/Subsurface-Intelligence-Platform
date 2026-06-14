import streamlit as st
from modules.log_display.utils.safe_keys import safe_key
from .shading_ui import render_shading_ui
from .zonation_ui import render_zonation_ui

from utils.state_manager import get_grouped_curve_options, get_masked_df



def render_curve_ui(df, track_index, las=None, prefix="log"):
    df_raw = get_masked_df()
    df = df_raw.copy()
    if df.empty:
        st.warning("Dataframe is empty. Please load data to configure curves.")
        return []

    st.markdown(f"### Track {track_index+1} Curve Settings")
    options = get_grouped_curve_options()
    available_curves = df.columns.tolist()
    valid_columns = df.columns.tolist()

    selected_curves_raw = st.multiselect(
        "Select Curves",
        options,
        default=options[:1],
        key=f"{prefix}_curves_{track_index}"
    )

    # 🔥 FILTER HEADER + INVALID
    selected_curves = [
        c for c in selected_curves_raw
        if c in valid_columns
    ]

    if not selected_curves:
        st.warning("No valid curves selected (header ignored).")
        return []
    scale_type = st.selectbox(
        "Scale Type",
        ["Linear", "Log"],
        key=f"{prefix}_scale_{track_index}"
    )

    curves_config = [] 
    
    for curve_idx, curve_name in enumerate(selected_curves):

        with st.expander(f"Curve: {curve_name}", expanded=(curve_idx == 0)):
            st.markdown(f"#### {curve_name}")
            reverse_axis = st.checkbox(
                "Reverse X-axis",
                False,
                key=f"{prefix}_reverse_{track_index}_{curve_idx}"
            )

            auto_range = st.checkbox(
                "Auto X Range",
                True,
                key=f"{prefix}_auto_{track_index}_{curve_idx}"
            )

            if auto_range:
                xmin = float(df[curve_name].min())
                xmax = float(df[curve_name].max())
            else:
                colx1, colx2 = st.columns(2)

                with colx1:
                    xmin = st.number_input(
                        "X Min",
                        value=float(df[curve_name].min()),
                        key=f"{prefix}_xmin_{track_index}_{curve_idx}"
                    )

                with colx2:
                    xmax = st.number_input(
                        "X Max",
                        value=float(df[curve_name].max()),
                        key=f"{prefix}_xmax_{track_index}_{curve_idx}"
                    )

            col1, col2, col3 = st.columns(3)
            # Line styling
            with col1:
                show_line = st.checkbox("Line", True, key=f"{prefix}_line_{track_index}_{curve_idx}")
                line_style = st.selectbox("Line Style", ["solid", "dash", "dot"],
                                          key=f"{prefix}_line_style_{track_index}_{curve_idx}")
                line_color = st.color_picker("Line Color", "#f97316",
                                             key=f"{prefix}_line_color_{track_index}_{curve_idx}")
                line_width = st.slider("Line Width", 1, 6, 2, key=f"{prefix}_line_width_{track_index}_{curve_idx}")

            # Marker styling
            with col2:
                show_marker = st.checkbox("Markers", False, key=f"{prefix}_marker_{track_index}_{curve_idx}")
                marker_symbol = st.selectbox("Marker Shape", ["circle", "square", "triangle-up", "diamond"],
                                             key=f"{prefix}_marker_symbol_{track_index}_{curve_idx}")
                marker_color = st.color_picker("Marker Color", "#22d3ee",
                                               key=f"{prefix}_marker_color_{track_index}_{curve_idx}")
                marker_size = st.slider("Marker Size", 4, 14, 6, key=f"{prefix}_marker_size_{track_index}_{curve_idx}")

            # Label styling
            with col3:
                show_label = st.checkbox("Data Labels", False, key=f"{prefix}_label_{track_index}_{curve_idx}")
                label_size = st.slider("Label Size", 8, 24, 12, key=f"{prefix}_label_size_{track_index}_{curve_idx}")
                label_precision = st.number_input("Precision", 0, 6, 2,
                                                  key=f"{prefix}_label_precision_{track_index}_{curve_idx}")
                label_color = st.color_picker("Label Color", "#000000",
                                              key=f"{prefix}_label_color_{track_index}_{curve_idx}")
                label_position = st.selectbox("Label Position",
                                              ["top", "bottom", "left", "right", "center"],
                                              index=0,
                                              key=f"{prefix}_label_position_{track_index}_{curve_idx}")
                label_step = st.number_input("Step", value=10.0, min_value=1.0, step=1.0,
                                             key=f"{prefix}_label_step_{track_index}_{curve_idx}")

            unit = ""
            if las and hasattr(las, "curves") and curve_name in las.curves:
                curve_obj = las.curves[curve_name]
                unit = getattr(curve_obj, "unit", "") or getattr(curve_obj, "UOM", "") or getattr(curve_obj, "UNIT", "")

            shading_config = render_shading_ui(df, prefix=f"{prefix}_shading_{track_index}_{curve_idx}")

        curves_config.append({
            "name": curve_name,
            "unit": unit,
            "xmin": xmin,
            "xmax": xmax,
            "reverse": reverse_axis,
            "line_enabled": show_line,
            "color": line_color,
            "style": line_style,
            "width": line_width,
            "marker_enabled": show_marker,
            "marker_symbol": marker_symbol,
            "marker_color": marker_color,
            "marker_size": marker_size,
            "label_enabled": show_label,
            "label_size": label_size,
            "label_precision": label_precision,
            "label_color": label_color,
            "label_position": label_position,
            "label_step": label_step,
            "shading": shading_config,
        })

    zones_config = render_zonation_ui(track_index, n_tracks=1)

    # 🔥 Gunakan tracks_ui sebagai source utama
    if "tracks_ui" not in st.session_state:
        st.session_state["tracks_ui"] = []

    while len(st.session_state["tracks_ui"]) <= track_index:
        st.session_state["tracks_ui"].append({})

    # 🔥 Ambil existing track (jangan overwrite name!)
    existing_track = st.session_state["tracks_ui"][track_index]

    # 🔥 Update hanya bagian curves & zones
    existing_track.update({
        "type": "curve",
        "name": existing_track.get("name", f"Track {track_index+1}"),
        "header_size": existing_track.get("header_size", 12),
        "header_color": existing_track.get("header_color", "#000000"),
        "scale_type": scale_type.lower(),
        "curves": curves_config,
        "zones": zones_config,
    })
    st.session_state["tracks_ui"][track_index] = existing_track

    return curves_config