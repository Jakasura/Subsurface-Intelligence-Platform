import streamlit as st
import time
import numpy as np

from ..spectral_engine import run_spectral
from .spectral_controls import spectral_controls
from .spectral_display import spectral_display
from ..volume_models import SpectralVolume

from ..visualization.freq_slice_viewer import show_freq_slice
from ..visualization.rgb_blend_viewer import show_rgb_blend_quick, show_rgb_blend_stft
from ..debug import (
    debug_volume_geometry,
    debug_orientation,
    debug_time_axis
)

from ..guided_stft.render_guided_stft import render_guided_stft
from ..visualization.render_3d_spectral import render_3d_spectral
from ..visualization.render_3d_rgb import render_3d_rgb

st.markdown("""
<style>

/* Target tombol berdasarkan key */
button[data-testid="stBaseButton-secondary"][key="clear_spec_btn"] {
    background: linear-gradient(135deg, #ef4444, #f97316) !important;
    color: white !important;
    border: none !important;
    font-weight: 600;
    border-radius: 12px;
}

/* Hover effect */
button[data-testid="stBaseButton-secondary"][key="clear_spec_btn"]:hover {
    background: linear-gradient(135deg, #dc2626, #ea580c) !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(249,115,22,0.3);
}

</style>
""", unsafe_allow_html=True)

def render_spectral_tab():
    st.subheader("Spectral Decomposition")

    # ==========================================
    # 🚨 GUARD: NO INPUT DATA
    # ==========================================
    if st.session_state.get("seismic_cube") is None:
        st.info("📂 Please load seismic cube first to use Spectral Decomposition")

        st.markdown("""
        ### Available after loading seismic or attributes:

        • Spectral Compute  
        • Frequency Slice Analysis  
        • RGB Blend Visualization  
        • Spectral Information Panel  
        • 3D Spectral View  
        • Debug Tools (disabled until data loaded)

        ---
        """)
        return

    # ======================================
    # DEBUG MODE TOGGLE (ONLY SHOW IF DATA EXISTS)
    # ======================================
    debug_mode = st.toggle("🐞 Debug Mode", value=False)

    cube = st.session_state.get("seismic_cube")
    header = st.session_state.get("seismic_header")

    # ======================================
    # DT HANDLING (FIX IMPORTANT)
    # ======================================
    dt = st.session_state.get("dt")

    if dt is None and header is not None:
        dt_raw = header.get("sample_interval_ms", 1.0)

        # auto detect ms vs sec
        dt = dt_raw / 1000 if dt_raw > 1 else dt_raw

    if dt is None:
        dt = 0.001  # fallback 1 ms

    st.session_state["dt"] = dt

    st.caption(f"⏱️ Sampling interval (dt): {dt:.6f} sec")

    # ======================================
    # SUB TABS
    # ======================================
    tabs = [
        "⚙️ Compute",
        "📊 Frequency Slice",
        "🎨 RGB Blend",
        "🧊 Spectral Info",
        "🌐 3D View"
    ]

    if debug_mode:
        tabs.append("🐞 Debug")

    tab_objects = st.tabs(tabs)

    tab_compute = tab_objects[0]
    tab_freq    = tab_objects[1]
    tab_rgb     = tab_objects[2]
    tab_info    = tab_objects[3]
    tab_3d      = tab_objects[4]

    if debug_mode:
        tab_debug = tab_objects[5]

    # ======================================
    # DEBUG TAB
    # ======================================
    if debug_mode:
        with tab_debug:

            st.subheader("🐞 Debug Panel")

            result = st.session_state.get("spectral_result")

            if result is None:
                st.info("No spectral result to debug.")
            else:
                cube = result["cube"]
                freqs = result["freqs"]

                header = {
                    "inlines": result["inlines"],
                    "crosslines": result["crosslines"],
                    "times": result["time"]
                }

                # ======================================
                # GEOMETRY CHECK
                # ======================================
                debug_volume_geometry(
                    cube[..., 0],
                    header,
                    name="Spectral Volume"
                )

                # ======================================
                # TIME CHECK
                # ======================================
                debug_time_axis(header["times"], dt)

                st.divider()

                # ======================================
                # SLICE DEBUG
                # ======================================
                st.write("### 🎯 Slice Orientation Check")

                il_idx = 0
                xl_idx = 0
                t_idx = cube.shape[2] // 2
                f_idx = 0

                # Inline slice
                inline_slice = cube[il_idx, :, :, f_idx]
                debug_orientation(
                    inline_slice,
                    header["times"],
                    header["crosslines"]
                )

                # Crossline slice
                xl_slice = cube[:, xl_idx, :, f_idx]
                debug_orientation(
                    xl_slice,
                    header["times"],
                    header["inlines"]
                )

                # Time slice
                t_slice = cube[:, :, t_idx, f_idx]
                debug_orientation(
                    t_slice,
                    header["crosslines"],
                    header["inlines"]
                )

    # ======================================
    # COMPUTE TAB
    # ======================================
    with tab_compute:

        config = None

        # ======================================
        # WORKFLOW MODE (NEW)
        # ======================================
        workflow_mode = st.radio(
            "Workflow Mode",
            ["Quick Compute", "Guided STFT"],
            horizontal=True
        )

        # ======================================
        # QUICK COMPUTE (EXISTING - UNCHANGED)
        # ======================================
        if workflow_mode == "Quick Compute":
            config = spectral_controls()
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🚀 Run Spectral", type="primary", use_container_width=True):

                    # clear old result (prevent memory stacking)
                    if "spectral_result" in st.session_state:
                        del st.session_state["spectral_result"]

                    try:
                        with st.spinner("Computing spectral decomposition..."):
                            start_time = time.time()
                            st.session_state["spectral_start_time"] = start_time

                            result = run_spectral(cube, dt, config, header=header)

                            end_time = time.time()
                            duration = end_time - start_time

                            st.session_state["spectral_end_time"] = end_time
                            st.session_state["spectral_duration"] = duration

                        if result is not None and isinstance(result, SpectralVolume):

                            st.session_state["spectral_result"] = {
                                "cube": result.data,
                                "freqs": result.freqs,
                                "inlines": result.inline,
                                "crosslines": result.crossline,
                                "time": result.time,
                                "method": config.method
                            }

                            st.session_state["spectral_last_run"] = time.strftime("%H:%M:%S")

                            st.success("✅ Spectral decomposition generated successfully!")
                            st.toast("Spectral computation completed 🚀")
                        else:
                            st.warning("⚠️ Spectral process finished, but result is empty or invalid.")

                    except Exception as e:
                        st.error("❌ Error occurred during spectral computation!")
                        st.exception(e)

            # =============================
            # CLEAR CACHE
            # =============================
            with col2:
                if st.button("🧹 Clear Spectral Cache", key="clear_spec_btn", use_container_width=True):
                    keys_to_delete = [
                        k for k in st.session_state.keys()
                        if k.startswith("spectral_cache_")
                    ]

                    for k in keys_to_delete:
                        del st.session_state[k]

                    if "spectral_result" in st.session_state:
                        del st.session_state["spectral_result"]

                    st.success(f"Cleared {len(keys_to_delete)} cache entries")
                    st.rerun()

            st.divider()

            # =============================
            # INFO PANEL
            # =============================
            st.write("📦 Original cube shape:", cube.shape)

            result = st.session_state.get("spectral_result")

            if result is not None:
                st.write("🧊 Spectral cube shape:", result["cube"].shape)
                st.write("🎯 Frequency count:", len(result["freqs"]))

                start_time = st.session_state.get("spectral_start_time")
                end_time = st.session_state.get("spectral_end_time")
                duration = st.session_state.get("spectral_duration")

                if start_time:
                    st.caption(f"🟢 Started at: {time.strftime('%H:%M:%S', time.localtime(start_time))}")

                if end_time:
                    st.caption(f"🔴 Finished at: {time.strftime('%H:%M:%S', time.localtime(end_time))}")

                if duration:
                    st.caption(f"⏱️ Computation time: {duration:.2f} seconds")

                st.success("🟢 Spectral result is ready for analysis!")

        elif workflow_mode == "Guided STFT":

            from ..spectral_config import STFTConfig
            config = STFTConfig()
            render_guided_stft(cube, dt, config, header)
            

    # ======================================
    # FREQUENCY SLICE TAB
    # ======================================
    with tab_freq:
        result = st.session_state.get("spectral_result")

        if result is None:
            st.info("Please run spectral analysis first.")
        else:
            spec_header = {
                "inlines": result["inlines"],
                "crosslines": result["crosslines"],
                "times": result["time"]
            }

            show_freq_slice(
                result["cube"],
                result["freqs"],
                header=spec_header,
                key_prefix="spec_freq_tab"
            )

    # ======================================
    # RGB BLEND TAB
    # ======================================
    with tab_rgb:

        mode = st.radio(
            "RGB Source",
            ["Quick Compute", "STFT Guided"],
            horizontal=True,
            key="rgb_source_mode"
        )

        # =========================================================
        # MODE 1 — QUICK (CWT / OMP / etc)
        # =========================================================
        if mode == "Quick Compute":

            result = st.session_state.get("spectral_result")

            if result is None:
                st.info("⚠️ Please run Spectral (CWT / OMP / Matching Pursuit) analysis first.")
                return

            show_rgb_blend_quick(result, key_prefix="rgb_quick")

        # =========================================================
        # MODE 2 — STFT
        # =========================================================
        else:

            result = st.session_state.get("stft_result")

            if result is None:
                st.info("⚠️ Please run STFT analysis first.")
                return

            show_rgb_blend_stft(result, key_prefix="rgb_stft")
            
    # ======================================
    # INFO VIEW TAB
    # ======================================
    with tab_info:

        spectral_result = st.session_state.get("spectral_result")
        stft_result = st.session_state.get("stft_result")

        if spectral_result is None and stft_result is None:
            st.info("Please run quick compute or STFT analysis first.")
        else:
            spectral_display()

    # ======================================
    # 3D VIEW TAB
    # ======================================
    with tab_3d:

        mode = st.radio(
            "Mode",
            ["Spectral 3D", "RGB 3D"],
            horizontal=True
        )

        if mode == "Spectral 3D":

            result = st.session_state.get("spectral_result")

            if result is None:
                st.info("Please run spectral analysis first.")
            else:
                render_3d_spectral(result)

        else:

            render_3d_rgb()