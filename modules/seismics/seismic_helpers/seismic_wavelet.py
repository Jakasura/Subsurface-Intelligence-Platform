# utils/seismic_wavelet.py

import numpy as np
import streamlit as st
import plotly.graph_objects as go
from io import BytesIO
import pandas as pd
from .seismic_wavelet_petrel import render_wavelet_tab_petrel

# =====================================================
# WAVELET GENERATION FUNCTIONS
# =====================================================

def ricker_wavelet(f_dom, length_ms=128, dt=0.004):
    """Generate zero-phase Ricker wavelet"""
    t_max = length_ms / 1000 / 2
    t = np.arange(-t_max, t_max, dt)
    pi2 = (np.pi**2) * (f_dom**2)
    wavelet = (1 - 2 * pi2 * t**2) * np.exp(-pi2 * t**2)
    return t, wavelet

def ormsby_wavelet(f1, f2, f3, f4, dt=0.004, n_samples=256):
    """Generate Ormsby wavelet"""
    t = np.arange(-n_samples//2, n_samples//2) * dt
    # Simple approximation
    wavelet = (np.sinc(f4*t) - np.sinc(f3*t)) - (np.sinc(f2*t) - np.sinc(f1*t))
    return t, wavelet

def klauder_wavelet(f_start, f_end, length_ms=128, dt=0.004):
    """Generate linear chirp (Klauder) wavelet"""
    t_max = length_ms / 1000 / 2
    t = np.arange(-t_max, t_max, dt)
    k = (f_end - f_start) / (2 * t_max)
    phase = 2 * np.pi * (f_start * t + 0.5 * k * t**2)
    wavelet = np.cos(phase)
    return t, wavelet

# =====================================================
# WAVELET EXTRACTION FROM GATHER
# =====================================================

def extract_wavelet_from_gather(gather, method="statistical"):
    """
    Extract wavelet from gather
    gather : np.ndarray (n_offset, n_time)
    method : "statistical" or "mean"
    """
    gather = np.asarray(gather)
    if method in ["statistical", "mean"]:
        wavelet = np.mean(gather, axis=0)
    else:
        raise ValueError(f"Unknown method: {method}")
    return wavelet

# =====================================================
# PLOTTING FUNCTION
# =====================================================

def plot_wavelet(t, wavelet, title="Wavelet"):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t, y=wavelet, mode="lines"))
    fig.update_layout(
        title=title,
        xaxis_title="Time (s)",
        yaxis_title="Amplitude",
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)

# =====================================================
# EXPORT FUNCTION
# =====================================================

def export_wavelet_csv(t, wavelet, label="wavelet"):
    df = pd.DataFrame({"time_s": t, "amplitude": wavelet})
    buffer = BytesIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)
    st.download_button(
        label=f"⬇ Export {label} CSV",
        data=buffer,
        file_name=f"{label}.csv",
        mime="text/csv",
        key=f"export_{label}"
    )

# =====================================================
# STREAMLIT WIDGET
# =====================================================
def render_wavelet_tab(
    gather=None,
    cube=None,
    dt=0.004,
    inline_numbers=None,
    crossline_numbers=None
):
    """
    Render Wavelet Extraction / Generation sub-tab
    gather : np.ndarray, optional, shape (n_offset, n_time)
    dt : sampling interval
    """

    tab_extraction, tab_petrel, tab_synthetic = st.tabs([
        "Extract Wavelet from Seismic",
        "Petrel Extraction",
        "Generate Synthetic Wavelet"
    ])

    # ----------------------
    # Extraction Tab
    # ----------------------
    with tab_extraction:

        if gather is None:

            st.info("Upload seismic cube first")


        else:

            method = st.selectbox(
                "Extraction Method",
                ["Statistical", "Stack"]
            )


            if st.button("Extract Wavelet", key="btn_extract_gather"):

                wavelet = extract_wavelet_from_cube(

                    gather,

                    method=method

                )

                t = np.arange(len(wavelet)) * dt

                st.session_state.gather_wavelet = wavelet

                st.session_state.gather_time = t


            if "gather_wavelet" in st.session_state:

                plot_wavelet(

                    st.session_state.gather_time,

                    st.session_state.gather_wavelet,

                    title=f"Extracted Wavelet ({method})"

                )


                export_wavelet_csv(

                    st.session_state.gather_time,

                    st.session_state.gather_wavelet,

                    label=f"extracted_{method}"

                )

    # ----------------------
    # Petrel Tab
    # ----------------------
    with tab_petrel:

        render_wavelet_tab_petrel(

            cube=cube,

            dt=dt,

            inline_numbers=inline_numbers,

            crossline_numbers=crossline_numbers

        )

    # ----------------------
    # Synthetic Tab
    # ----------------------
    with tab_synthetic:
        synth_type = st.selectbox("Synthetic Wavelet Type", ["Ricker", "Ormsby", "Klauder"])

        if synth_type == "Ricker":
            f_dom = st.slider("Dominant Frequency (Hz)", 5, 80, 25)
            length_ms = st.slider("Length (ms)", 32, 512, 128)
            t, wavelet = ricker_wavelet(f_dom, length_ms, dt)

        elif synth_type == "Ormsby":
            f1 = st.number_input("f1 (Hz)", 5.0)
            f2 = st.number_input("f2 (Hz)", 10.0)
            f3 = st.number_input("f3 (Hz)", 40.0)
            f4 = st.number_input("f4 (Hz)", 60.0)
            n_samples = st.slider("Number of samples", 64, 1024, 256)
            t, wavelet = ormsby_wavelet(f1, f2, f3, f4, dt, n_samples)

        else:  # Klauder
            f_start = st.slider("Start Frequency (Hz)", 5, 40, 5)
            f_end = st.slider("End Frequency (Hz)", 10, 80, 40)
            length_ms = st.slider("Length (ms)", 32, 512, 128)
            t, wavelet = klauder_wavelet(f_start, f_end, length_ms, dt)


        if st.button("Generate Synthetic Wavelet", key="btn_synth"):

            st.session_state.synthetic_wavelet = wavelet

            st.session_state.synthetic_time = t


        if "synthetic_wavelet" in st.session_state:

            plot_wavelet(

                st.session_state.synthetic_time,

                st.session_state.synthetic_wavelet,

                title=f"{synth_type} Synthetic Wavelet"

            )


            export_wavelet_csv(

                st.session_state.synthetic_time,

                st.session_state.synthetic_wavelet,

                label=f"{synth_type}_synthetic"

            )



# =====================================================
# WAVELET EXTRACTION FROM SEISMIC CUBE
# =====================================================
def extract_wavelet_from_cube(
    cube,
    method="statistical",
    normalize=True,
    zero_phase=True
):
    """
    Extract wavelet from full seismic cube

    cube shape:
    (n_inline, n_xline, n_time)

    Returns:
    wavelet (1D)
    """

    cube = np.asarray(cube)

    # reshape ke kumpulan trace
    traces = cube.reshape(-1, cube.shape[-1])

    # ---------- statistical wavelet ----------
    if method == "Statistical":

        wavelet = np.mean(traces, axis=0)


    elif method == "Stack":

        wavelet = np.sum(traces, axis=0)


    else:

        raise ValueError(method)


    # ---------- zero phase center ----------
    if zero_phase:

        peak = np.argmax(np.abs(wavelet))

        shift = len(wavelet)//2 - peak

        wavelet = np.roll(wavelet, shift)


    # ---------- normalize ----------
    if normalize:

        wavelet = wavelet / np.max(np.abs(wavelet))


    return wavelet
