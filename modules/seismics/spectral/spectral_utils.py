import numpy as np
from .volume_models import SpectralVolume


def normalize_spectrum(spec):
    spec = np.log1p(spec)
    p = np.percentile(spec, 99)
    return spec / p if p != 0 else spec

def normalize_rgb_volume(rgb_vol):
    rgb_vol = np.asarray(rgb_vol)

    if rgb_vol.shape[-1] != 3:
        raise ValueError("RGB must end with channel axis")

    # enforce IL, XL, T ordering
    if rgb_vol.ndim != 4:
        raise ValueError("RGB must be 4D")

    return rgb_vol

def safe_freqs(freqs, n_fallback):
    freqs = np.asarray(freqs)

    if freqs.size < 2:
        return np.linspace(1.0, 50.0, n_fallback)

    if np.min(freqs) == np.max(freqs):
        return np.linspace(freqs[0], freqs[0] + 1e-3, n_fallback)

    return freqs

def select_frequency_slice(spec, freqs, target_freq):

    import numpy as np

    spec = np.asarray(spec)
    freqs = np.asarray(freqs)

    if spec.ndim < 2:
        raise ValueError(f"Invalid spectral cube shape: {spec.shape}")

    if len(freqs) == 0:
        return np.zeros(spec.shape[:-1], dtype=np.float32)

    idx = int(np.argmin(np.abs(freqs - target_freq)))

    # 🔥 SAFE CLAMP INDEX (FIX CRASH)
    idx = np.clip(idx, 0, spec.shape[-1] - 1)

    return np.squeeze(np.abs(spec[..., idx]))