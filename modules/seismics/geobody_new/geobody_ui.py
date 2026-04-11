import streamlit as st
import numpy as np

from .attributes import get_input_volume
from .engine import run_geobody_extraction

from ..seismic_helpers.seismic_viewer import interactive_3d_geobody_viewer_new

# ======================================
# 🔥 CARD STYLE (GLOBAL)
# ======================================
card_style = """
    background: linear-gradient(180deg, #0b1220, #060a18);
    border-radius: 16px;
    border: 1px solid rgba(249,115,22,0.35);
    text-align: center;
    padding: 20px;
    box-shadow: 2px 2px 8px rgba(0,0,0,0.2);
"""

def render_cards(metrics_dict, cols_per_row=3):
    metrics_list = list(metrics_dict.items())

    for i in range(0, len(metrics_list), cols_per_row):
        row = metrics_list[i:i+cols_per_row]
        cols = st.columns(len(row), gap="large")

        for col, (title, value) in zip(cols, row):
            with col:
                st.markdown(
                    f"""
                    <div style="{card_style}">
                        <div style="font-size:14px; font-weight:600; color:#f97316;">
                            {title}
                        </div>
                        <div style="font-size:26px; font-weight:700; color:#e5e7eb; margin-top:5px;">
                            {value}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )


def load_horizon_uploader(label, key):
    file = st.file_uploader(label, type=["npy"], key=key)

    if file is not None:
        data = np.load(file)
        st.success(f"{label} loaded: {data.shape}")
        return data

    return None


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

        st.markdown("### Constraint")

        constraint_mode = st.selectbox(
            "Constraint Type",
            ["None", "Time Window", "Horizon + Window", "Between Horizons"]
        )

        # ------------------------
        # TIME WINDOW (🔥 INPUT MANUAL)
        # ------------------------
        if constraint_mode == "Time Window":

            tmin = st.number_input("Start Time (ms)", value=float(times.min()))
            tmax = st.number_input("End Time (ms)", value=float(times.max()))

            constraint_params = {
                "mode": "time",
                "tmin": tmin,
                "tmax": tmax
            }

        # ------------------------
        # HORIZON + WINDOW
        # ------------------------
        elif constraint_mode == "Horizon + Window":

            horizon = load_horizon_uploader("Upload Horizon (.npy)", "geo_horizon")

            if horizon is not None:
                window = st.number_input("Window (ms)", 0.0, 500.0, 50.0)

                direction = st.radio("Direction", ["below", "above"])

                constraint_params = {
                    "mode": "horizon",
                    "horizon": horizon,
                    "window": window,
                    "direction": direction
                }

        # ------------------------
        # BETWEEN HORIZONS
        # ------------------------
        elif constraint_mode == "Between Horizons":

            top = load_horizon_uploader("Top Horizon (.npy)", "geo_top")
            base = load_horizon_uploader("Base Horizon (.npy)", "geo_base")

            if top is not None and base is not None:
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
    if st.button("▶ Extract Geobody"):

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

        interactive_3d_geobody_viewer_new(
            cube=attr,
            mask=mask,
            header=header,
            key_prefix="geo"
        )