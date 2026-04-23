import streamlit as st
import numpy as np
import plotly.graph_objects as go
import pandas as pd

from .seismic_spectrum import (
    spectrum_from_slice,
    spectrum_from_cube,
    plot_frequency_spectrum,
    detect_dominant_frequency,
    compute_spectral_centroid,
    compute_rms_frequency,
    compute_bandwidth,
    estimate_vertical_resolution,
)

from .spectrum_export import (
    export_spectrum_xlsx,
    export_2d_spectrum_xlsx
)


def render_spectrum_tab():

    st.subheader("Frequency Spectrum")

    cube_2d = st.session_state.get("seismic_cube_2d")
    cube_3d = st.session_state.get("seismic_cube_3d")

    # =================================================
    # NO DATA
    # =================================================
    if cube_2d is None and cube_3d is None:

        st.info("📂 Please load seismic cube first to use Frequency Spectrum")

        st.markdown("""
        ### Available after loading seismic:

        • 2D Slice Spectrum  
        • Overlay Spectrum  
        • Dominant Frequency  
        • Spectral Centroid  
        • RMS Frequency  
        • Bandwidth  
        • Vertical Resolution  
        • Export Spectrum to Excel  

        ---
        """)
        return

    # =================================================
    # DETECT DATA
    # =================================================
    if cube_3d is not None:
        cube = cube_3d
        header = st.session_state.get("seismic_header", {})
        n_il, n_xl, n_t = cube.shape
        inlines = header.get("inlines", list(range(n_il)))
        xlines = header.get("crosslines", list(range(n_xl)))
        dimension = "3D"
    else:
        cube = cube_2d
        header = {}
        cube = cube[np.newaxis, :, :]
        n_il, n_xl, n_t = cube.shape
        inlines = [0]
        xlines = list(range(n_xl))
        dimension = "2D"

    default_dt_ms = header.get("sample_interval_ms", 4.0)

    spec_tab_2d, spec_tab_overlay = st.tabs([
        "2D Slice Spectrum",
        "Overlay Spectrum"
    ])

    # =================================================
    # 2D SLICE TAB
    # =================================================
    with spec_tab_2d:

        dt_ms = st.number_input("Sample Interval dt (ms)", 0.1, 20.0, float(default_dt_ms), key="dt_2d")
        dt = dt_ms / 1000.0
        nyquist = 1 / (2 * dt)

        st.caption(f"Nyquist Frequency: {nyquist:.1f} Hz")

        # -------------------------
        # Slice selection
        # -------------------------
        if dimension == "3D":
            slice_type = st.radio("Slice Type", ["Inline", "Crossline"], horizontal=True)

            if slice_type == "Inline":
                selected_il = st.select_slider("Inline", options=inlines, value=inlines[len(inlines)//2])
                idx = inlines.index(selected_il)
                label = selected_il
            else:
                selected_xl = st.select_slider("Crossline", options=xlines, value=xlines[len(xlines)//2])
                idx = xlines.index(selected_xl)
                label = selected_xl
        else:
            slice_type = "Line"
            idx = 0
            label = 0

        # -------------------------
        # Frequency range
        # -------------------------
        fmin, fmax = st.slider("Frequency Range (Hz)", 0.0, float(nyquist), (0.0, float(nyquist)))

        freq, spec = spectrum_from_slice(cube, slice_type, idx, dt)

        mask = (freq >= fmin) & (freq <= fmax)
        freq_plot = freq[mask]
        spec_plot = spec[mask]

        fig = plot_frequency_spectrum(freq_plot, spec_plot, label=f"{slice_type} {label}")
        fig.update_xaxes(range=[fmin, fmax])
        st.plotly_chart(fig, use_container_width=True)

        # -------------------------
        # Interpretation
        # -------------------------
        if len(freq_plot) > 0:

            f_dom, amp_dom = detect_dominant_frequency(freq_plot, spec_plot, fmin=1.0)
            centroid = compute_spectral_centroid(freq_plot, spec_plot, fmin=1.0)
            rms = compute_rms_frequency(freq_plot, spec_plot, fmin=1.0)
            f_low, f_high = compute_bandwidth(freq_plot, spec_plot, fmin=1.0)

            velocity = st.number_input("Average Seismic Velocity (m/s)", value=2500)
            resolution = estimate_vertical_resolution(velocity, f_dom)

            st.markdown("## 🛢 Reservoir Interpretation")

            col1, col2, col3 = st.columns(3)
            col1.metric("Dominant Frequency", f"{f_dom:.2f} Hz" if f_dom else "—")
            col1.metric("Spectral Centroid", f"{centroid:.2f} Hz" if centroid else "—")

            col2.metric("RMS Frequency", f"{rms:.2f} Hz" if rms else "—")
            col2.metric("Bandwidth", f"{f_low:.1f}-{f_high:.1f}" if f_low else "—")

            col3.metric("Velocity", f"{velocity}")
            col3.metric("Resolution", f"{resolution:.2f} m" if resolution else "—")

            # Export
            export_2d_spectrum_xlsx(
                [{"label": f"{slice_type}_{label}", "freq": freq_plot, "spec": spec_plot}],
                [{
                    "dominant_frequency": f_dom,
                    "centroid": centroid,
                    "rms": rms
                }],
                suffix=f"{slice_type}_{label}"
            )

    # =================================================
    # OVERLAY TAB
    # =================================================
    with spec_tab_overlay:

        dt_ms = st.number_input("Sample Interval dt (ms)", 0.1, 20.0, float(default_dt_ms), key="dt_overlay")
        dt = dt_ms / 1000.0
        nyquist = 1 / (2 * dt)

        fig = go.Figure()
        overlay_metrics = []
        overlay_data = []

        def add_spec(freq, spec, name):
            fig.add_trace(go.Scatter(x=freq, y=spec, mode="lines", name=name))
            overlay_data.append({"label": name, "freq": freq, "spec": spec})

        # Whole cube
        if st.checkbox("Whole Cube", True):
            f, s = spectrum_from_cube(cube, dt)
            add_spec(f, s, "Whole Cube")

        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

        if overlay_data:
            export_spectrum_xlsx(overlay_data, overlay_metrics)