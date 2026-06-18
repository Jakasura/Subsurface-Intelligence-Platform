import streamlit as st
import numpy as np
import plotly.graph_objects as go

from utils.render_cards import render_cards

from .seismic_spectrum import (
    spectrum_from_slice,
    spectrum_from_cube,
    plot_frequency_spectrum,
    detect_dominant_frequency,
    compute_spectral_centroid,
    compute_rms_frequency,
    compute_bandwidth,
    estimate_vertical_resolution,
    estimate_tuning_thickness,
    compute_peak_frequency,
    compute_spectral_flatness,
    compute_frequency_rolloff,
    compute_frequency_spread,
    compute_band_energy,
    classify_frequency_band,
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

        col_a, col_b = st.columns(2)

        with col_a:
            spectrum_type = st.selectbox(
                "Spectrum Type",
                [
                    "Amplitude",
                    "Power",
                    "dB"
                ],
                key="spectrum_type"
            )

        with col_b:
            window_type = st.selectbox(
                "FFT Window",
                [
                    "None",
                    "Hanning",
                    "Hamming",
                    "Blackman"
                ],
                key="fft_window"
            )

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
        freq, spec = spectrum_from_slice(cube, slice_type, idx, dt, window=window_type, spectrum_type=spectrum_type)
        mask = (freq >= fmin) & (freq <= fmax)
        freq_plot = freq[mask]
        spec_plot = spec[mask]
        fig = plot_frequency_spectrum(freq_plot, spec_plot, label=f"{slice_type} {label}")
        fig.update_xaxes(range=[fmin,fmax], title="Frequency (Hz)")
        fig.update_layout(hovermode="x unified", height=500)
        st.plotly_chart(fig, use_container_width=True)

        # -------------------------
        # Interpretation
        # -------------------------
        if len(freq_plot) > 0:

            f_dom, amp_dom = detect_dominant_frequency(freq_plot, spec_plot, fmin=1.0)
            if f_dom:

                if f_dom > nyquist * 0.8:

                    st.warning(
                        f"""
                        ⚠ Dominant frequency {f_dom:.1f} Hz 
                        is close to Nyquist {nyquist:.1f} Hz.
                        Possible aliasing risk.
                        """
                    )
            centroid = compute_spectral_centroid(freq_plot, spec_plot, fmin=1.0)
            peak_freq, peak_amp = compute_peak_frequency(freq_plot, spec_plot)
            flatness = compute_spectral_flatness(spec_plot)
            rolloff = compute_frequency_rolloff(freq_plot, spec_plot)
            spread = compute_frequency_spread(freq_plot, spec_plot)
            low_energy = compute_band_energy(freq_plot, spec_plot, 0, 20)
            mid_energy = compute_band_energy(freq_plot, spec_plot, 20, 50)
            high_energy = compute_band_energy(freq_plot, spec_plot, 50, nyquist)
            dominant_band = classify_frequency_band(
                low_energy,
                mid_energy,
                high_energy
            )
            rms = compute_rms_frequency(freq_plot, spec_plot, fmin=1.0)
            f_low, f_high = compute_bandwidth(freq_plot, spec_plot, fmin=1.0)

            velocity = st.number_input("Average Seismic Velocity (m/s)", value=2500)
            resolution = estimate_vertical_resolution(velocity, f_dom)
            tuning = estimate_tuning_thickness(velocity, centroid)

            st.markdown("## 🛢 Reservoir Interpretation")

            spectral_metrics = {
                "Dominant Frequency":f"{f_dom:.2f} Hz" if f_dom else "—",
                "Spectral Centroid":f"{centroid:.2f} Hz" if centroid else "—",
                "RMS Frequency":f"{rms:.2f} Hz" if rms else "—",
                "Bandwidth":f"{f_low:.1f}-{f_high:.1f} Hz" if f_low and f_high else "—",
                "Velocity":f"{velocity}" if velocity else "—",
                "Resolution":f"{resolution:.2f} m" if resolution else "—",
                "Tuning Thickness":f"{tuning:.2f} m" if tuning else "—",
                "Peak Frequency":f"{peak_freq:.2f} Hz" if peak_freq else "—",
                "Peak Amplitude":f"{peak_amp:.2f}" if peak_amp else "—",
                "Spectral Flatness":f"{flatness:.3f}" if flatness else "—",
                "Roll-off Frequency":f"{rolloff:.2f} Hz" if rolloff else "—",
                "Frequency Spread":f"{spread:.2f} Hz" if spread else "—",
                "Low Band Energy":f"{low_energy:.1f} %",
                "Mid Band Energy":f"{mid_energy:.1f} %",
                "High Band Energy":f"{high_energy:.1f} %",
                "Dominant Band":dominant_band,
            }

            render_cards(
                spectral_metrics,
                cols_per_row=3
            )
            st.markdown(
                """
                <div style="height:35px;"></div>
                """,
                unsafe_allow_html=True
            )
            # Export
            export_2d_spectrum_xlsx(
                [{"label": f"{slice_type}_{label}", "freq": freq_plot, "spec": spec_plot}],
                [{
                    "dominant_frequency": f_dom,
                    "centroid": centroid,
                    "rms": rms,
                    "bandwidth_low": f_low,
                    "bandwidth_high": f_high,
                    "velocity": velocity,
                    "resolution": resolution,
                    "tuning_thickness": tuning,
                    "nyquist": nyquist,
                    "window": window_type,
                    "spectrum_type": spectrum_type,
                    "peak_frequency": peak_freq,
                    "peak_amplitude": peak_amp,
                    "spectral_flatness": flatness,
                    "rolloff_frequency": rolloff,
                    "frequency_spread": spread,
                    "low_energy": low_energy,
                    "mid_energy": mid_energy,
                    "high_energy": high_energy,
                    "dominant_band": dominant_band,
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

        col1,col2 = st.columns(2)


        with col1:

            overlay_type = st.selectbox(
                "Overlay Spectrum Type",
                [
                    "Amplitude",
                    "Power",
                    "dB"
                ],
                key="overlay_type"
            )


        with col2:

            overlay_window = st.selectbox(
                "Overlay FFT Window",
                [
                    "None",
                    "Hanning",
                    "Hamming",
                    "Blackman"
                ],
                key="overlay_window"
            )
        @st.cache_data(show_spinner=False)
        def cached_cube_spectrum(
            cube,
            dt,
            spectrum_type,
            window
        ):

            return spectrum_from_cube(
                cube,
                dt=dt,
                window=window,
                spectrum_type=spectrum_type
            )
        f,s = cached_cube_spectrum(cube, dt, overlay_type, overlay_window)
        add_spec(f, s, "Whole Cube")

        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

        if overlay_data:
            export_spectrum_xlsx(overlay_data, overlay_metrics)