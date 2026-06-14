import streamlit as st
from ..spectral_config import SpectralConfig, DEFAULT_SPECTRAL_CONFIG


def spectral_controls():
    st.subheader("Parameters")

    cfg = DEFAULT_SPECTRAL_CONFIG

    config = SpectralConfig(
        method=st.selectbox(
            "Method",
            ["CWT", "S-Transform", "Matching Pursuit", "OMP"],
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
    # CWT
    # =========================
    if config.method == "CWT":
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
    # S-TRANSFORM (UPDATED)
    # =========================
    elif config.method == "S-Transform":

        st.markdown("### S-Transform Advanced Controls")

        config.stran_k = st.slider(
            "Gaussian factor (k)",
            0.5, 3.0,
            float(cfg.stran_k),
            0.1
        )

        config.stran_decay = st.slider(
            "Energy decay factor",
            0.1, 5.0,
            getattr(cfg, "stran_decay", 1.0),
            0.1
        )

        config.stran_freq_blend = st.slider(
            "Frequency blend (smooth ↔ sharp)",
            0.0, 1.0,
            getattr(cfg, "stran_freq_blend", 0.5),
            0.05
        )

        config.stran_smooth_time = st.slider(
            "Time smoothing",
            0, 10,
            getattr(cfg, "stran_smooth_time", 2),
            1
        )

        config.stran_normalization = st.selectbox(
            "Normalization mode",
            ["global", "robust", "trace"],
            index=0
        )
        

    # =========================
    # Matching Pursuit
    # =========================
    elif config.method == "Matching Pursuit":

        st.subheader("Matching Pursuit (Sparse Seismic Reconstruction)")

        # =========================
        # CORE PARAMETERS (IMPORTANT)
        # =========================
        st.subheader(" 🎯 Core Controls")

        config.mp_iterations = st.slider(
            "Iterations",
            10, 200,
            cfg.mp_iterations
        )

        config.mp_freq_bands = st.slider(
            "Frequency bands",
            8, 64,
            cfg.mp_freq_bands
        )

        config.mp_threshold = st.slider(
            "Convergence threshold",
            0.05, 0.5,
            cfg.mp_threshold,
            0.01
        )

        config.mp_decay = st.slider(
            "Decay factor",
            0.1, 3.0,
            cfg.mp_decay,
            0.1
        )

        config.mp_trace_blending = st.slider(
            "Trace blending strength",
            0.0, 0.5,
            cfg.mp_trace_blending,
            0.01
        )

        config.mp_atom_type = st.selectbox(
            "Atom type",
            ["Gabor", "Ricker", "Morlet"],
            index=0
        )
        # =========================
        # SEISMIC QUALITY LAYER
        # =========================
        with st.expander("🧠 Seismic Quality Control"):

            config.mp_coherence_boost = st.slider(
                "Coherence boost",
                0.0, 0.5,
                cfg.mp_coherence_boost,
                0.01
            )

            config.mp_lateral_smooth = st.slider(
                "Lateral coherence",
                0.0, 0.5,
                cfg.mp_lateral_smooth,
                0.01
            )

            config.mp_residual_alpha = st.slider(
                "Residual alpha",
                0.1, 1.0,
                cfg.mp_residual_alpha,
                0.05
            )

            config.mp_phase_preserve = st.checkbox(
                "Preserve phase (seismic-like)",
                value=cfg.mp_phase_preserve
            )

        with st.expander("🧪 Advanced Research Mode"):
            config.mp_freq_balance = st.slider(
                "Frequency balance (low ↔ high)",
                -1.0, 1.0,
                cfg.mp_freq_balance,
                0.05
            )

            config.mp_sigma_decay = st.slider(
                "Sigma decay (time ↔ freq resolution)",
                0.5, 3.0,
                cfg.mp_sigma_decay,
                0.1
            )

            config.mp_freq_epsilon = st.slider(
                "Low-frequency boost (epsilon)",
                1e-4, 1e-2,
                cfg.mp_freq_epsilon,
                1e-4
            )

            config.mp_freq_normalized = st.checkbox(
                "Normalize frequency scale",
                value=cfg.mp_freq_normalized
            )

    # =========================
    # OMP (NEW METHOD)
    # =========================
    elif config.method == "OMP":

        st.subheader("Orthogonal Matching Pursuit (Stable Seismic Decomposition)")

        # =========================
        # CORE PARAMETERS
        # =========================
        st.subheader("🎯 Core Stability Engine")

        config.omp_iterations = st.slider(
            "OMP Iterations",
            5, 50,
            cfg.omp_iterations
        )

        config.omp_freq_bands = st.slider(
            "Frequency bands",
            8, 64,
            cfg.omp_freq_bands
        )

        config.omp_time_atoms = st.slider(
            "Time atoms",
            4, 20,
            cfg.omp_time_atoms
        )

        config.omp_atom_type = st.selectbox(
            "Atom type",
            ["gabor", "ricker", "morlet"],
            index=0
        )

        config.omp_sigma_decay = st.slider(
            "Sigma decay",
            0.5, 3.0,
            cfg.omp_sigma_decay
        )

        config.omp_threshold = st.slider(
            "Residual threshold",
            0.05, 0.2,
            cfg.omp_threshold
        )

        # =========================
        # OMP STABILITY ENGINE
        # =========================
        with st.expander("🧠 Orthogonal Stability Controls"):

            config.omp_lateral_smooth = st.slider(
                "Lateral smooth",
                0.0, 0.3,
                cfg.omp_lateral_smooth
            )

            config.omp_trace_blending = st.slider(
                "Trace blending",
                0.0, 0.5,
                cfg.omp_trace_blending
            )

            config.omp_coherence_boost = st.slider(
                "Coherence boost",
                0.0, 0.5,
                cfg.omp_coherence_boost
            )

            config.omp_residual_alpha = st.slider(
                "Residual alpha (OMP stability)",
                0.1, 1.0,
                cfg.omp_residual_alpha,
                0.05
            )

            config.omp_phase_preserve = st.checkbox(
                "Phase preserve",
                value=cfg.omp_phase_preserve
            )

        # =========================
        # FREQUENCY CONTROL
        # =========================
        with st.expander("📊 Frequency Control"):

            config.omp_freq_balance = st.slider(
                "Frequency balance",
                0.5, 2.5,
                cfg.omp_freq_balance
            )

            config.omp_freq_epsilon = st.slider(
                "Frequency epsilon",
                0.0, 0.1,
                cfg.omp_freq_epsilon
            )

        # =========================
        # THRESHOLD CONTROL
        # =========================
        with st.expander("🎯 Threshold Control"):

            config.omp_threshold_mode = st.selectbox(
                "Threshold mode",
                ["fixed", "adaptive"],
                index=0 if cfg.omp_threshold_mode == "fixed" else 1
            )

            if config.omp_threshold_mode == "adaptive":

                config.omp_threshold_min = st.slider(
                    "Threshold min",
                    0.01, 0.2,
                    cfg.omp_threshold_min,
                    0.01
                )

                config.omp_threshold_max = st.slider(
                    "Threshold max",
                    0.05, 0.3,
                    cfg.omp_threshold_max,
                    0.01
                )
    st.session_state["spectral_config"] = config
    return config