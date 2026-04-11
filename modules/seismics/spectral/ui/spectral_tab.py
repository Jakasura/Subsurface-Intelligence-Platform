import streamlit as st
import time
import numpy as np

from ..spectral_engine import run_spectral
from .spectral_controls import spectral_controls
from .spectral_display import spectral_display
from ..volume_models import SpectralVolume

from ..visualization.freq_slice_viewer import show_freq_slice
from ..visualization.rgb_blend_viewer import show_rgb_blend
from ..debug import (
    debug_volume_geometry,
    debug_orientation,
    debug_time_axis
)

from ..visualization.viewer import interactive_3d_spectral, interactive_3d_rgb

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

        config = spectral_controls()

        col1, col2 = st.columns(2)

        # =============================
        # RUN BUTTON
        # =============================
        with col1:
            if st.button("🚀 Run Spectral", type="primary", use_container_width=True):

                # clear old result (prevent memory stacking)
                if "spectral_result" in st.session_state:
                    del st.session_state["spectral_result"]

                try:
                    with st.spinner("Computing spectral decomposition..."):
                        result = run_spectral(cube, dt, config, header=header)

                    if result is not None and isinstance(result, SpectralVolume):

                        st.session_state["spectral_result"] = {
                            "cube": result.data,
                            "freqs": result.freqs,
                            "inlines": result.inline,
                            "crosslines": result.crossline,
                            "time": result.time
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

            last_run = st.session_state.get("spectral_last_run")
            if last_run:
                st.caption(f"🕒 Last computed at: {last_run}")

            st.success("🟢 Spectral result is ready for analysis!")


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
        result = st.session_state.get("spectral_result")

        if result is None:
            st.info("Please run spectral analysis first.")
        else:
            spec = SpectralVolume(
                data=result["cube"],
                inline=result["inlines"],
                crossline=result["crosslines"],
                time=result["time"],
                freqs=result["freqs"]
            )

            spec_header = {
                "inlines": spec.inline,
                "crosslines": spec.crossline,
                "times": spec.time
            }

            show_rgb_blend(
                spec,
                freqs=spec.freqs,
                header=spec_header
            )
            
    # ======================================
    # INFO VIEW TAB
    # ======================================
    with tab_info:
        result = st.session_state.get("spectral_result")

        if result is None:
            st.info("Please run spectral analysis first.")
        else:
            spectral_display()

    # ======================================
    # 3D VIEW TAB
    # ======================================
    with tab_3d:

        mode = st.radio(
            "Mode",
            ["Spectral", "RGB"],
            horizontal=True
        )

        if mode == "Spectral":

            result = st.session_state.get("spectral_result")

            if result is not None:

                # pilih frekuensi
                freqs = result["freqs"]
                freqs_np = np.asarray(freqs)

                f = st.slider(
                    "Frequency (Hz)",
                    float(freqs_np.min()),
                    float(freqs_np.max()),
                    float(freqs_np[len(freqs_np)//2]),
                    key="spec3d_freq"
                )

                # convert ke index
                f_idx = int(np.argmin(np.abs(freqs_np - f)))

                cube_3d = result["cube"][..., f_idx]

                interactive_3d_spectral(
                    cube_3d,
                    header={
                        "inlines": result["inlines"],
                        "crosslines": result["crosslines"],
                        "times": result["time"]
                    },
                    key_prefix="spec3d_main"
                )

        else:

            if "rgb_cube" in st.session_state:
                interactive_3d_rgb(
                    st.session_state["rgb_cube"],
                    header=st.session_state.get("seismic_header"),
                    key_prefix="rgb3d_main"
                )
            else:
                st.warning("No RGB cube available")