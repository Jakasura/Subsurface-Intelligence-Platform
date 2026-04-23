# shading_ui.py
import streamlit as st
from modules.log_display.utils.color_utils import ALL_COLORSCALES


PATTERN_OPTIONS = [
    "Solid",
    "Dots",
    "Horizontal Lines",
    "Vertical Lines",
    "Cross",
    "Diagonal /",
    "Diagonal \\",
    "X Cross",
]


def render_shading_ui(df, prefix="shading"):
    enable = st.checkbox("Enable Shading", key=f"{prefix}_enable")
    if not enable:
        return None

    with st.expander("Shading Settings", expanded=True):

        shading_type = st.selectbox(
            "Shading Type",
            ["To Baseline", "To Baseline Multi", "Between Two Curves", "To Track Border"],
            key=f"{prefix}_type"
        )

        baseline_val = 0.0
        baseline_mode = "Left"

        color_single = "#888888"
        pattern = "Solid"
        pattern_size = 6
        pattern_density = 0.4
        opacity = 0.3

        color_left = "#ff0000"
        pattern_left = "Solid"
        pattern_size_left = 6
        pattern_density_left = 0.4
        opacity_left = 0.3

        color_right = "#00ff00"
        pattern_right = "Solid"
        pattern_size_right = 6
        pattern_density_right = 0.4
        opacity_right = 0.3

        main_curve = None
        ref_curve = None
        fill_mode = "Full"
        colorscale = None
        enable_colorscale = False

        def common_pattern_ui(local_prefix, title=None):
            if title:
                st.markdown(f"**{title}**")

            ptn = st.selectbox(
                "Pattern",
                PATTERN_OPTIONS,
                key=f"{local_prefix}_pattern"
            )
            ptn_size = st.slider(
                "Pattern Size",
                2, 20, 6,
                key=f"{local_prefix}_pattern_size"
            )
            ptn_density = st.slider(
                "Pattern Density",
                0.1, 1.0, 0.4,
                key=f"{local_prefix}_pattern_density"
            )
            op = st.slider(
                "Opacity",
                0.0, 1.0, 0.3,
                key=f"{local_prefix}_opacity"
            )
            return ptn, ptn_size, ptn_density, op

        if shading_type == "Between Two Curves":
            main_curve = st.selectbox(
                "Main Curve",
                df.columns.tolist(),
                key=f"{prefix}_main_curve"
            )
            ref_options = [c for c in df.columns if c != main_curve]
            ref_curve = st.selectbox(
                "Reference Curve",
                ref_options,
                key=f"{prefix}_ref_curve"
            )
            fill_mode = st.selectbox(
                "Fill Mode",
                ["Full", "Partial"],
                key=f"{prefix}_fill_mode"
            )
            color_single = st.color_picker(
                "Shading Color",
                color_single,
                key=f"{prefix}_color"
            )
            pattern, pattern_size, pattern_density, opacity = common_pattern_ui(prefix)

        elif shading_type == "To Baseline Multi":
            baseline_mode = st.selectbox(
                "Baseline Shading Mode",
                ["Left", "Right", "2 Side"],
                key=f"{prefix}_baseline_mode"
            )
            baseline_val = st.number_input(
                "Baseline Value",
                value=baseline_val,
                key=f"{prefix}_baseline"
            )

            if baseline_mode == "Left":
                st.markdown("**Left Side Settings**")
                color_left = st.color_picker(
                    "Left Color",
                    color_left,
                    key=f"{prefix}_color_left"
                )
                pattern_left, pattern_size_left, pattern_density_left, opacity_left = common_pattern_ui(
                    f"{prefix}_left"
                )

            elif baseline_mode == "Right":
                st.markdown("**Right Side Settings**")
                color_right = st.color_picker(
                    "Right Color",
                    color_right,
                    key=f"{prefix}_color_right"
                )
                pattern_right, pattern_size_right, pattern_density_right, opacity_right = common_pattern_ui(
                    f"{prefix}_right"
                )

            elif baseline_mode == "2 Side":
                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**Left Side Settings**")
                    color_left = st.color_picker(
                        "Left Color",
                        color_left,
                        key=f"{prefix}_color_left"
                    )
                    pattern_left = st.selectbox(
                        "Left Pattern",
                        PATTERN_OPTIONS,
                        key=f"{prefix}_left_pattern"
                    )
                    pattern_size_left = st.slider(
                        "Left Pattern Size",
                        2, 20, 6,
                        key=f"{prefix}_left_pattern_size"
                    )
                    pattern_density_left = st.slider(
                        "Left Pattern Density",
                        0.1, 1.0, 0.4,
                        key=f"{prefix}_left_pattern_density"
                    )
                    opacity_left = st.slider(
                        "Left Opacity",
                        0.0, 1.0, 0.3,
                        key=f"{prefix}_left_opacity"
                    )

                with col2:
                    st.markdown("**Right Side Settings**")
                    color_right = st.color_picker(
                        "Right Color",
                        color_right,
                        key=f"{prefix}_color_right"
                    )
                    pattern_right = st.selectbox(
                        "Right Pattern",
                        PATTERN_OPTIONS,
                        key=f"{prefix}_right_pattern"
                    )
                    pattern_size_right = st.slider(
                        "Right Pattern Size",
                        2, 20, 6,
                        key=f"{prefix}_right_pattern_size"
                    )
                    pattern_density_right = st.slider(
                        "Right Pattern Density",
                        0.1, 1.0, 0.4,
                        key=f"{prefix}_right_pattern_density"
                    )
                    opacity_right = st.slider(
                        "Right Opacity",
                        0.0, 1.0, 0.3,
                        key=f"{prefix}_right_opacity"
                    )

        elif shading_type == "To Baseline":
            baseline_val = st.number_input(
                "Baseline Value",
                value=baseline_val,
                key=f"{prefix}_baseline"
            )
            color_single = st.color_picker(
                "Shading Color",
                color_single,
                key=f"{prefix}_color"
            )
            pattern, pattern_size, pattern_density, opacity = common_pattern_ui(prefix)

        elif shading_type == "To Track Border":
            color_single = st.color_picker(
                "Shading Color",
                color_single,
                key=f"{prefix}_color"
            )
            pattern, pattern_size, pattern_density, opacity = common_pattern_ui(prefix)

        if shading_type != "To Baseline Multi":
            enable_colorscale = st.checkbox(
                "Enable Color Scale",
                key=f"{prefix}_enable_colorscale"
            )
            if enable_colorscale:
                colorscale = st.selectbox(
                    "Color Scale",
                    ALL_COLORSCALES,
                    key=f"{prefix}_colorscale"
                )

    return {
        "enabled": enable,
        "type": shading_type,

        "pattern": pattern,
        "pattern_size": pattern_size,
        "pattern_density": pattern_density,
        "opacity": opacity,

        "baseline": baseline_val,
        "baseline_multi": baseline_mode,

        "color_single": color_single,

        "color_left": color_left if baseline_mode in ["Left", "2 Side"] else None,
        "pattern_left": pattern_left if baseline_mode in ["Left", "2 Side"] else None,
        "pattern_size_left": pattern_size_left if baseline_mode in ["Left", "2 Side"] else None,
        "pattern_density_left": pattern_density_left if baseline_mode in ["Left", "2 Side"] else None,
        "opacity_left": opacity_left if baseline_mode in ["Left", "2 Side"] else None,

        "color_right": color_right if baseline_mode in ["Right", "2 Side"] else None,
        "pattern_right": pattern_right if baseline_mode in ["Right", "2 Side"] else None,
        "pattern_size_right": pattern_size_right if baseline_mode in ["Right", "2 Side"] else None,
        "pattern_density_right": pattern_density_right if baseline_mode in ["Right", "2 Side"] else None,
        "opacity_right": opacity_right if baseline_mode in ["Right", "2 Side"] else None,

        "main_curve": main_curve,
        "ref_curve": ref_curve,
        "fill_mode": fill_mode,

        "enable_colorscale": enable_colorscale,
        "colorscale": colorscale,
    }