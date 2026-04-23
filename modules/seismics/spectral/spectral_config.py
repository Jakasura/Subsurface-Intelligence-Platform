from dataclasses import dataclass
from typing import Tuple


@dataclass
class STFTConfig:

    # =========================
    # WINDOW CONTROL
    # =========================
    stft_window_ms: float = 9.0
    stft_nfft: int = 256

    # =========================
    # SMOOTHING
    # =========================
    stft_freq_smooth: float = 0.5
    stft_time_smooth: float = 0.5

    # =========================
    # OUTPUT CONTROL
    # =========================
    selected_freqs: tuple = ()

    # =========================
    # PERFORMANCE (FUTURE READY)
    # =========================
    use_cache: bool = False

@dataclass
class SpectralConfig:
    method: str = "CWT"

    # =========================
    # GLOBAL FREQUENCY CONTROL
    # =========================
    freq_min: float = 10.0
    freq_max: float = 80.0

    # =========================
    # CWT
    # =========================
    wavelet: str = "morl"
    scales: int = 64

    # =========================
    # S-TRANSFORM
    # =========================
    stran_k: float = 1.0
    stran_decay: float = 1.0
    stran_freq_blend: float = 0.5
    stran_smooth_time: int = 2
    stran_normalization: str = "global"
    stran_freq_bands: int = 24

    # =====================================================
    # MATCHING PURSUIT (MP)
    # =====================================================
    # MP core
    mp_iterations: int = 10
    mp_freq_bands: int = 24
    mp_decay: float = 1.0
    mp_sigma_decay: float = 1.0
    mp_atom_type: str = "gabor"

    # Frequency shaping
    mp_freq_balance: float = 0.3
    mp_freq_epsilon: float = 1e-3
    mp_freq_normalized: bool = True

    # Stability / seismic quality
    mp_lateral_smooth: float = 0.15
    mp_coherence_boost: float = 0.2
    mp_threshold: float = 0.15
    mp_trace_blending: float = 0.2
    mp_residual_alpha: float = 0.6
    mp_phase_preserve: bool = True


    # =====================================================
    # ORTHOGONAL MATCHING PURSUIT (OMP ONLY CLEAN VERSION)
    # =====================================================

    # CORE
    omp_iterations: int = 6
    omp_freq_bands: int = 24
    omp_time_atoms: int = 10
    omp_atom_type: str = "gabor"

    # THRESHOLD CONTROL
    omp_threshold: float = 0.09
    omp_threshold_min: float = 0.07
    omp_threshold_max: float = 0.12
    omp_threshold_mode: str = "fixed"

    # ATOM SHAPE
    omp_sigma_decay: float = 1.0

    # FREQUENCY BEHAVIOR
    omp_freq_balance: float = 1.2
    omp_freq_epsilon: float = 0.05

    # RESIDUAL CONTROL
    omp_residual_alpha: float = 0.8

    # COHERENCE / SEISMIC STRUCTURE
    omp_lateral_smooth: float = 0.12
    omp_trace_blending: float = 0.2
    omp_coherence_boost: float = 0.2

    # PHASE CONTROL
    omp_phase_preserve: bool = True

    # OUTPUT
    output: str = "amplitude"
    freq_rgb: Tuple[float, float, float] = (20, 40, 60)

    # =========================
    # ADVANCED GLOBAL SETTINGS
    # =========================
    spectral_normalization: str = "robust"
    spectral_denoise: bool = False
    spectral_adaptive_freq: bool = True


DEFAULT_SPECTRAL_CONFIG = SpectralConfig()