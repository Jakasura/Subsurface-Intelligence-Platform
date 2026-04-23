def compute_cwt(volume, dt, config):

    import numpy as np
    import pywt
    from ..spectral_utils import normalize_spectrum

    # =========================================================
    # SAFE INPUT
    # =========================================================
    cube = np.asarray(volume.data).copy()
    n_il, n_xl, n_t = cube.shape

    scales = np.arange(1, config.scales)
    wavelet = config.wavelet

    # =========================================================
    # ORIGINAL GEOMETRY (KEY FIX)
    # =========================================================
    geo_il = volume.inline
    geo_xl = volume.crossline
    geo_t  = volume.time

    geo_il = np.asarray(geo_il)
    geo_xl = np.asarray(geo_xl)
    geo_t  = np.asarray(geo_t)

    # =========================================================
    # FLATTEN TRACES
    # =========================================================
    cube_2d = cube.reshape(n_il * n_xl, n_t, order="C")

    # dummy trace (for freq reference)
    dummy_trace = cube_2d[0]

    coef, freqs = pywt.cwt(
        dummy_trace,
        scales,
        wavelet,
        sampling_period=dt
    )

    freqs = np.abs(freqs)

    f_mask = (freqs >= config.freq_min) & (freqs <= config.freq_max)
    freqs_sel = freqs[f_mask]

    # =========================================================
    # TRACE PROCESSING
    # =========================================================
    def compute_trace(trace):

        coef, _ = pywt.cwt(
            trace,
            scales,
            wavelet,
            sampling_period=dt
        )

        coef = coef[f_mask]
        amp = np.abs(coef)

        # (time, freq)
        return normalize_spectrum(amp.T)

    # =========================================================
    # PROCESS ALL TRACES
    # =========================================================
    n_trace = cube_2d.shape[0]
    n_freq = len(freqs_sel)

    spec_2d = np.zeros((n_trace, n_t, n_freq), dtype=np.float32)

    for i in range(n_trace):
        spec_2d[i] = compute_trace(cube_2d[i])

    # =========================================================
    # RESHAPE BACK TO VOLUME
    # =========================================================
    spec_cube = spec_2d.reshape(n_il, n_xl, n_t, n_freq, order="C")

    # =========================================================
    # RETURN FULL GEOMETRY SAFE OUTPUT
    # =========================================================
    return {
        "cube": spec_cube,
        "freqs": freqs_sel,

        # =========================
        # FIX: ALWAYS RETURN ORIGINAL GEOMETRY
        # =========================
        "geometry": {
            "inlines": geo_il,
            "crosslines": geo_xl,
            "time": volume.time,
        },

        # safety metadata
        "shape": {
            "il": n_il,
            "xl": n_xl,
            "t": n_t,
            "freq": n_freq
        }
    }