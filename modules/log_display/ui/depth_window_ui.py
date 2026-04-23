import streamlit as st
import numpy as np

def render_depth_window_ui(depth, prefix="main"):

    # =========================
    # Clean depth (hindari NaN / string)
    # =========================
    depth = np.array(depth, dtype=float)
    depth = depth[~np.isnan(depth)]

    if len(depth) == 0:
        st.warning("Depth data is empty or invalid.")
        return {"enabled": False, "top": 0, "size": 0, "bottom": 0}

    depth_min = float(np.min(depth))
    depth_max = float(np.max(depth))
    total_range = depth_max - depth_min

    # =========================
    # Default window
    # =========================
    default_window = min(200.0, total_range if total_range > 0 else 1.0)

    # =========================
    # SAFE session value
    # =========================
    stored_window = st.session_state.get(f"{prefix}_window_size", default_window)

    # 🔥 CLAMP supaya tidak error
    max_window = float(total_range) if total_range > 0 else 1.0
    safe_window_value = max(1.0, min(float(stored_window), max_window))

    # =========================
    # UI
    # =========================
    with st.expander("🪟 Depth Window", expanded=True):

        enable_window = st.checkbox(
            "Enable Depth Window",
            value=st.session_state.get(f"{prefix}_window_enabled", True),
            key=f"{prefix}_window_enabled"
        )

        window_size = st.number_input(
            "Window Size",
            min_value=1.0,
            max_value=max_window,
            value=safe_window_value,  # ✅ aman
            step=1.0,
            key=f"{prefix}_window_size"
        )

        # =========================
        # Start depth
        # =========================
        default_start = float(st.session_state.get(f"{prefix}_window_top", depth_min))

        start_depth_raw = st.text_input(
            "Start Depth",
            value=f"{default_start:.4f}",
            key=f"{prefix}_window_top_text"
        )

        try:
            start_depth = float(str(start_depth_raw).replace(",", "."))
        except Exception:
            start_depth = default_start

        # 🔥 Clamp start depth
        max_top = max(depth_min, depth_max - float(window_size))
        start_depth = max(depth_min, min(start_depth, max_top))

        end_depth = start_depth + float(window_size)

        # Save
        st.session_state[f"{prefix}_window_top"] = float(start_depth)

        st.caption(
            f"Visible depth: {start_depth:.2f} - {min(end_depth, depth_max):.2f}"
        )

    return {
        "enabled": bool(enable_window),
        "top": float(start_depth),
        "size": float(window_size),
        "bottom": float(end_depth),
    }