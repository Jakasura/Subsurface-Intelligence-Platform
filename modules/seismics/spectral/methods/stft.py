def compute_stft(volume, dt, config):

    import numpy as np
    from scipy.signal import stft
    from ..spectral_utils import normalize_spectrum

    # =========================================================
    # SAFE INPUT (SAMA SEPERTI CWT)
    # =========================================================
    cube = np.asarray(volume.data).copy()
    n_il, n_xl, n_t = cube.shape

    # =========================================================
    # CONFIG
    # =========================================================
    nperseg = config.window
    noverlap = int(config.window * config.overlap)

    # =========================================================
    # ORIGINAL GEOMETRY (WAJIB)
    # =========================================================
    geo_il = np.asarray(volume.inline)
    geo_xl = np.asarray(volume.crossline)
    geo_t  = np.asarray(volume.time)

    # =========================================================
    # FLATTEN TRACES
    # =========================================================
    cube_2d = cube.reshape(n_il * n_xl, n_t, order="C")

    # =========================================================
    # STFT PARAMS
    # =========================================================
    stft_kwargs = dict(
        fs=1 / dt,
        window="hann",
        nperseg=nperseg,
        noverlap=noverlap,
        boundary=None,      # 🔥 FIX (no artificial padding)
        padded=False        # 🔥 FIX
    )

    # =========================================================
    # REFERENCE TRACE
    # =========================================================
    f, t_stft, _ = stft(cube_2d[0], **stft_kwargs)

    # convert ke ms kalau perlu
    t_stft = t_stft

    # =========================================================
    # FILTER FREQUENCY
    # =========================================================
    f_mask = (f >= config.freq_min) & (f <= config.freq_max)
    f_sel = f[f_mask]
    n_freq = len(f_sel)

    # =========================================================
    # PREALLOC
    # =========================================================
    n_trace = cube_2d.shape[0]
    spec_2d = np.zeros((n_trace, n_t, n_freq), dtype=np.float32)

    # =========================================================
    # INTERPOLATION GRID (ONCE ONLY)
    # =========================================================
    t_orig = geo_t

    # =========================================================
    # TRACE PROCESSING
    # =========================================================
    for i in range(n_trace):

        _, _, Zxx = stft(cube_2d[i], **stft_kwargs)

        Zxx = Zxx[f_mask]           # (freq, t_stft)
        amp = np.abs(Zxx)

        # 🔥 VECTOR INTERPOLATION (NO LOOP PER FREQ)
        amp_interp = np.zeros((n_freq, n_t), dtype=np.float32)

        for j in range(n_freq):
            amp_interp[j] = np.interp(
                t_orig,
                t_stft,
                amp[j],
                left=0.0,
                right=0.0
            )

        # (time, freq)
        spec_2d[i] = normalize_spectrum(amp_interp.T)

    # =========================================================
    # RESHAPE BACK
    # =========================================================
    spec_cube = spec_2d.reshape(n_il, n_xl, n_t, n_freq, order="C")

    # =========================================================
    # RETURN (SAMA FORMAT DENGAN CWT)
    # =========================================================
    return {
        "cube": spec_cube,
        "freqs": f_sel,

        # 🔥 PENTING
        "geometry": {
            "inlines": geo_il,
            "crosslines": geo_xl,
            "time": geo_t,
        },

        "shape": {
            "il": n_il,
            "xl": n_xl,
            "t": n_t,
            "freq": n_freq
        }
    }