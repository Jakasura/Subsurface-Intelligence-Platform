import streamlit as st
import numpy as np

from .attributes import get_input_volume
from .engine import run_geobody_extraction
from .horizon_registry import get_available_horizons_3d

from .geobody_viewer import interactive_3d_geobody_viewer
from utils.render_cards import render_cards


def render_geobody_ui():

    st.subheader("Geobody Extraction")

    # ==========================================
    # 🚨 GUARD: NO INPUT DATA
    # ==========================================
    if st.session_state.get("seismic_cube") is None:
        st.info("📂 Please load seismic cube first to use Geobody Extraction")

        st.markdown("""
        ### Available after loading seismic or attributes:

        • Geobody Extraction  
        • Time Window Constraint  
        • Horizon-based Constraint  
        • Between Horizons Filtering  
        • 3D Geobody Visualization  
        • Volume & Statistics Analysis  

        ---
        """)
        return 
    # ==========================================
    # SOURCE
    # ==========================================
    st.markdown("### 📦 Input Volume")
    source = st.selectbox("Input Source", ["Seismic", "Attribute", "Spectral", "RGB Blend"])

    attr = get_input_volume(source)

    if attr is None:
        st.warning(f"{source} data not available")
        return

    header = st.session_state.get("seismic_header", {})
    dt = header.get("sample_interval_ms", 1.0)
    times = np.arange(attr.shape[2]) * dt

    # ==========================================
    # PREPROCESS
    # ==========================================
    use_abs = False
    if source == "Seismic":
        use_abs = st.checkbox("Use Absolute Amplitude", True)

    # ==========================================
    # 🔥 CONSTRAINT UI
    # ==========================================
    constraint_params = None
    with st.expander("🔥 Constraint Settings", expanded=True):
        constraint_mode = st.selectbox(
            "Constraint Type",
            ["None", "Time Window", "Horizon + Window", "Between Horizons"]
        )
        horizons = get_available_horizons_3d()

        # TIME WINDOW (🔥 INPUT MANUAL)
        if constraint_mode == "Time Window":
            tmin = st.number_input("Start Time (ms)", value=float(times.min()))
            tmax = st.number_input("End Time (ms)", value=float(times.max()))
            constraint_params = {
                "mode": "time",
                "tmin": tmin,
                "tmax": tmax
            }

        # HORIZON + WINDOW
        elif constraint_mode == "Horizon + Window":
            if len(horizons) == 0:
                st.warning("No 3D horizon available")
            else:
                names = [h["id"] for h in horizons]
                selected = st.selectbox("Select Horizon", names)
                hz = next(h for h in horizons if h["id"] == selected)
                window = st.number_input("Window (ms)", 0.0, 500.0, 50.0)
                direction = st.radio("Direction", ["below", "above"])
                constraint_params = {
                    "mode": "horizon",
                    "horizon": hz,
                    "window": window,
                    "direction": direction
                }

        # BETWEEN HORIZONS
        elif constraint_mode == "Between Horizons":
            if len(horizons) < 2:
                st.warning("Need minimum 2 horizons")
            else:
                names = [h["id"] for h in horizons]
                top_name = st.selectbox("Top Horizon", names, key="geo_top_hz")
                base_name = st.selectbox("Base Horizon", names, key="geo_base_hz")
                top = next(h for h in horizons if h["id"] == top_name)
                base = next(h for h in horizons if h["id"] == base_name)
                constraint_params = {
                    "mode": "between",
                    "top": top,
                    "base": base
                }

    # ==========================================
    # PARAMETER
    # ==========================================
    with st.expander("⚙️ Geobody Parameters", expanded=True):
        p70 = float(np.percentile(attr, 70))
        p95 = float(np.percentile(attr, 95))
        st.caption(f"Min: {attr.min():.4f} | Max: {attr.max():.4f}")
        tmin = st.slider("Min Threshold", float(attr.min()), float(attr.max()), p70)
        tmax = st.slider("Max Threshold", float(attr.min()), float(attr.max()), p95)

        min_size = st.number_input("Min Body Size", 100, 1000000, 1000)
        smooth_sigma = st.slider("Smoothing", 0.0, 3.0, 0.0)

    # ==========================================
    # RUN
    # ==========================================
    if st.button("▶ Extract Geobody", type="primary"):
        mask, labeled, stats, num = run_geobody_extraction(
            attr,
            times,
            params={
                "tmin": tmin,
                "tmax": tmax,
                "min_size": min_size,
                "smooth_sigma": smooth_sigma,
                "use_abs": use_abs
            },
            constraint_params=constraint_params
        )

        st.session_state["geobody_constraint"] = constraint_params

        st.session_state["geobody_mask"] = mask
        st.session_state["geobody_label"] = labeled
        st.session_state["geobody_stats"] = stats
        st.session_state["geobody_count"] = num
        st.success(f"{num} geobodies detected")
        st.toast("Geobody Calculated Completed 🚀")

    st.divider()
    st.subheader("Geobody Extraction Result")

    # ==========================================
    # RESULT
    # ==========================================
    mask = st.session_state.get("geobody_mask")

    if mask is not None:

        stats = st.session_state.get("geobody_stats", {})
        num_body = st.session_state.get("geobody_count", 0)

        # ======================================
        # FORMAT VALUE
        # ======================================
        volume = stats.get("volume_voxels", 0)
        mean_val = stats.get("mean_value", 0)

        volume_fmt = f"{volume:,}"
        mean_fmt = f"{mean_val:.4f}" if mean_val is not None else "-"

        # ======================================
        # PREPARE METRICS
        # ======================================
        metrics = {
            "Bodies": f"{num_body:,}",
            "Volume": volume_fmt,
            "Mean": mean_fmt
        }

        # ======================================
        # RENDER CARDS
        # ======================================
        render_cards(metrics, cols_per_row=3)

        # ======================================
        # VISUALIZATION
        # ======================================
        st.markdown("### Visualization")

        interactive_3d_geobody_viewer(
            cube=attr,
            mask=mask,
            header=header,
            key_prefix="geo",
            horizon_constraint=
            st.session_state.get(
                "geobody_constraint",
                None
            )
        )