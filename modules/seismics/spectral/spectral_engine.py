import numpy as np
from .spectral_methods import compute_spectral
from .spectral_cache import build_cache_key, load_cache, save_cache
from .volume_models import SeismicVolume, SpectralVolume


def run_spectral(volume, dt, config, header=None):

    # =========================================
    # BUILD BASE VOLUME (SAFE + CONSISTENT)
    # =========================================
    if isinstance(volume, np.ndarray):
        il, xl, t = volume.shape

        # =========================
        # INLINE & CROSSLINE
        # =========================
        inline = (
            np.asarray(header["inlines"])
            if header and "inlines" in header
            else np.arange(il)
        )

        crossline = (
            np.asarray(header["crosslines"])
            if header and "crosslines" in header
            else np.arange(xl)
        )

        # =========================
        # 🔥 TIME FIX (CRITICAL)
        # =========================
        if header and "sample_interval_ms" in header:
            dt_ms = header["sample_interval_ms"]
            time = np.arange(t, dtype=np.float32) * dt_ms   # ✅ 0–801 ms
        else:
            # fallback → tetap ms supaya konsisten
            time = np.arange(t, dtype=np.float32) * dt * 1000

        volume = SeismicVolume(
            data=volume,
            inline=inline,
            crossline=crossline,
            time=time
        )

    # =========================================
    # CACHE
    # =========================================
    key = build_cache_key(volume.data, config)
    cached = load_cache(key)

    if cached:
        return cached

    # =========================================
    # RUN SPECTRAL
    # =========================================
    result = compute_spectral(volume, dt, config)

    # =========================================
    # GEOMETRY HANDLING (ANTI BUG)
    # =========================================
    geom = result.get("geometry", {})

    inline = np.asarray(geom.get("inlines", volume.inline))
    crossline = np.asarray(geom.get("crosslines", volume.crossline))
    time = np.asarray(geom.get("time", volume.time))

    # 🔥 VALIDATION (SUPER IMPORTANT)
    assert len(inline) == result["cube"].shape[0], "Inline mismatch after spectral"
    assert len(crossline) == result["cube"].shape[1], "Crossline mismatch after spectral"
    assert len(time) == result["cube"].shape[2], "Time mismatch after spectral"

    # =========================================
    # BUILD SPECTRAL VOLUME
    # =========================================
    spec = SpectralVolume(
        data=result["cube"],      # (IL, XL, T, F)
        inline=inline,
        crossline=crossline,
        time=time,
        freqs=result["freqs"]
    )

    save_cache(key, spec)
    return spec