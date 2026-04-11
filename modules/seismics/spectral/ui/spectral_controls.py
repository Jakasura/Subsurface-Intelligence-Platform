import streamlit as st
from ..spectral_config import SpectralConfig, DEFAULT_SPECTRAL_CONFIG


def spectral_controls():
    st.subheader("Parameters")

    cfg = DEFAULT_SPECTRAL_CONFIG

    config = SpectralConfig(
        method=st.selectbox(
            "Method",
            ["STFT", "CWT", "S-Transform", "Matching Pursuit"],
            index=0
        )
    )

    # frequency range
    freq_min, freq_max = st.slider(
        "Frequency range (Hz)",
        1.0, 120.0,
        (float(cfg.freq_min), float(cfg.freq_max))
    )
    config.freq_min = freq_min
    config.freq_max = freq_max

    # =========================
    # STFT
    # =========================
    if config.method == "STFT":
        config.window = st.slider(
            "Window size",
            16, 256,
            cfg.window
        )

        config.overlap = st.slider(
            "Overlap",
            0.0, 0.9,
            cfg.overlap
        )

    # =========================
    # CWT
    # =========================
    elif config.method == "CWT":
        config.wavelet = st.selectbox(
            "Wavelet",
            ["morl", "mexh", "gaus1"],
            index=0
        )

        config.scales = st.slider(
            "Number of scales",
            16, 128,
            cfg.scales
        )

    # =========================
    # S-transform
    # =========================
    elif config.method == "S-Transform":
        config.stran_k = st.slider(
            "Gaussian factor (k)",
            0.5, 2.0,
            float(cfg.stran_k),
            0.1
        )

    # =========================
    # Matching Pursuit
    # =========================
    elif config.method == "Matching Pursuit":
        config.mp_iterations = st.slider(
            "Iterations",
            10, 200,
            cfg.mp_iterations
        )

    return config