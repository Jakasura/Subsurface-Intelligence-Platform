from dataclasses import dataclass
from typing import Tuple


@dataclass
class SpectralConfig:
    method: str = "STFT"

    freq_min: float = 10.0
    freq_max: float = 80.0

    window: int = 128
    overlap: float = 0.5

    wavelet: str = "morl"
    scales: int = 64

    mp_iterations: int = 80
    stran_k: float = 1.0

    output: str = "amplitude"

    freq_rgb: Tuple[float, float, float] = (20, 40, 60)


DEFAULT_SPECTRAL_CONFIG = SpectralConfig()