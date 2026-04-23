# ui/lithology_ui.py

import streamlit as st
from typing import List, Dict, Any


# =========================================================
# MAIN ENTRY
# =========================================================

def render_lithology_ui(track_index: int) -> Dict[str, Any]:
    """
    Render Lithology Track UI
    Returns lithology configuration dict
    """

    st.markdown("### 🪨 Lithology Configuration")

    # -----------------------------------------
    # BASIC SETTINGS
    # -----------------------------------------

    col1, col2 = st.columns(2)

    with col1:
        header_mode = st.selectbox(
            "Header Display Mode",
            ["Auto", "Color", "Pattern"],
            key=f"lith_header_mode_{track_index}"
        )

        legend_enabled = st.checkbox(
            "Show Legend",
            value=True,
            key=f"lith_legend_{track_index}"
        )

    with col2:
        render_mode = st.selectbox(
            "Pattern Mode",
            ["PNG Image", "Vector Pattern"],
            key=f"lith_render_mode_{track_index}"
        )

        sort_mode = st.selectbox(
            "Stack Order",
            ["As Input", "Descending Volume"],
            key=f"lith_sort_mode_{track_index}"
        )

    st.divider()

    # -----------------------------------------
    # ZONE CONFIGURATION
    # -----------------------------------------

    st.markdown("### 📐 Depth Intervals")

    n_intervals = st.number_input(
        "Number of Intervals",
        min_value=1,
        max_value=50,
        value=1,
        step=1,
        key=f"lith_intervals_{track_index}"
    )

    intervals_data = []

    for i in range(n_intervals):

        with st.expander(f"Interval {i+1}", expanded=True):

            col_top, col_bot = st.columns(2)

            with col_top:
                top = st.number_input(
                    "Top Depth",
                    value=0.0,
                    key=f"lith_top_{track_index}_{i}"
                )

            with col_bot:
                bottom = st.number_input(
                    "Bottom Depth",
                    value=100.0,
                    key=f"lith_bottom_{track_index}_{i}"
                )

            st.markdown("#### Lithology Composition")

            n_lith = st.number_input(
                "Number of Lithologies",
                min_value=1,
                max_value=10,
                value=1,
                key=f"lith_count_{track_index}_{i}"
            )

            lith_list = []
            total_volume = 0.0

            for j in range(n_lith):

                st.markdown(f"##### Lithology {j+1}")

                col1, col2, col3 = st.columns(3)

                with col1:
                    name = st.text_input(
                        "Name",
                        value=f"Lith_{j+1}",
                        key=f"lith_name_{track_index}_{i}_{j}"
                    )

                    volume = st.number_input(
                        "Volume (%)",
                        min_value=0.0,
                        max_value=100.0,
                        value=100.0 / n_lith,
                        key=f"lith_vol_{track_index}_{i}_{j}"
                    )

                    total_volume += volume

                with col2:
                    color = st.color_picker(
                        "Color",
                        "#fbbf24",
                        key=f"lith_color_{track_index}_{i}_{j}"
                    )

                    pattern_scale = st.slider(
                        "Pattern Scale",
                        0.1,
                        5.0,
                        1.0,
                        key=f"lith_pattern_scale_{track_index}_{i}_{j}"
                    )

                with col3:
                    pattern_name = st.text_input(
                        "Pattern File / Name",
                        value="sand.png" if render_mode == "PNG Image" else "diagonal",
                        key=f"lith_pattern_{track_index}_{i}_{j}"
                    )

                    order = st.number_input(
                        "Stack Order",
                        min_value=1,
                        max_value=20,
                        value=j + 1,
                        key=f"lith_order_{track_index}_{i}_{j}"
                    )

                lith_list.append(
                    {
                        "name": name,
                        "volume": volume,
                        "color": color,
                        "pattern": pattern_name,
                        "pattern_scale": pattern_scale,
                        "order": order,
                    }
                )

            # ---------------------------------
            # Volume Validation
            # ---------------------------------

            if abs(total_volume - 100.0) > 0.01:
                st.error(f"Total volume must equal 100%. Current: {total_volume:.2f}%")
            else:
                st.success("Volume total = 100% ✔")

            # ---------------------------------
            # Sorting
            # ---------------------------------

            if sort_mode == "Descending Volume":
                lith_list = sorted(lith_list, key=lambda x: x["volume"], reverse=True)
            else:
                lith_list = sorted(lith_list, key=lambda x: x["order"])

            intervals_data.append(
                {
                    "top": top,
                    "bottom": bottom,
                    "lithologies": lith_list,
                }
            )

    # -----------------------------------------
    # FINAL CONFIG RETURN
    # -----------------------------------------

    config = {
        "type": "lithology",
        "render_mode": "png" if render_mode == "PNG Image" else "pattern",
        "header_mode": header_mode.lower(),
        "legend_enabled": legend_enabled,
        "sort_mode": sort_mode.lower().replace(" ", "_"),
        "intervals": intervals_data,
    }

    return config