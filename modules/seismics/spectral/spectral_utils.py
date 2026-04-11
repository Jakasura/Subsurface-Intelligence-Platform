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


def select_frequency_slice(spec, freqs, target_freq):
    import numpy as np

    # =========================
    # OBJECT MODE (KEEP FEATURE)
    # =========================
    if hasattr(spec, "get_freq_by_value"):
        return spec.get_freq_by_value(target_freq)

    # =========================
    # SAFE CONVERSION LAYER (NEW FIX)
    # =========================
    spec = np.asarray(spec)

    # kalau ternyata 1D memoryview / flattened → fail early
    if spec.ndim < 2:
        raise ValueError(f"Invalid spectral cube shape: {spec.shape}")

    freqs = np.asarray(freqs)
    idx = int(np.argmin(np.abs(freqs - target_freq)))

    # =========================
    # SAFE SLICE (FIX MEMORYVIEW ISSUE)
    # =========================
    try:
        return np.squeeze(np.abs(spec[..., idx]))
    except TypeError:
        # fallback HARD COPY
        spec = np.array(spec)
        return np.squeeze(np.abs(spec[..., idx]))