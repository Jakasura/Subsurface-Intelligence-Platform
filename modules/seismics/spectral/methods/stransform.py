def compute_stransform(volume, dt, config):

    import numpy as np
    from scipy.signal import hilbert

    cube = np.asarray(volume.data, dtype=np.float32)
    n_il, n_xl, n_t = cube.shape

    cube_2d = cube.reshape(n_il * n_xl, n_t)

    # =========================
    # PARAMETER
    # =========================
    k = getattr(config, "stran_k", 1.0)
    decay = getattr(config, "stran_decay", 1.0)
    blend = getattr(config, "stran_freq_blend", 0.5)

    # 🔥 FIX: DEFINE FREQUENCY BANDS (INI KUNCI)
    n_freq = max(8, min(getattr(config, "stran_freq_bands", 24), 128))

    time = np.arange(n_t)

    spec_2d = np.zeros((cube_2d.shape[0], n_t, n_freq), dtype=np.float32)

    # =========================
    # FREQUENCY SCALES (SIMULATED S-TRANSFORM BANDS)
    # =========================
    freq_scales = np.linspace(config.freq_min, config.freq_max, n_freq)

    for i in range(cube_2d.shape[0]):

        trace = cube_2d[i]

        # analytic signal
        analytic = hilbert(trace)
        envelope = np.abs(analytic)

        for j, f in enumerate(freq_scales):

            # =========================
            # FREQUENCY MODULATION (CORE FIX)
            # =========================
            phase = 2 * np.pi * f * time * dt
            modulation = np.cos(phase)

            band = envelope * modulation

            # smoothing controlled by k
            window = max(3, int(10 * k))
            band = np.convolve(
                band,
                np.ones(window) / window,
                mode="same"
            )

            # nonlinear enhancement
            band = np.abs(band) ** (1.0 + blend)

            # decay control (frequency attenuation)
            band *= np.exp(-f / (10.0 * decay))

            spec_2d[i, :, j] = band

    # reshape back to volume
    spec_cube = spec_2d.reshape(n_il, n_xl, n_t, n_freq)

    # =========================
    # REAL FREQUENCY AXIS (IMPORTANT FOR RGB)
    # =========================
    freqs = freq_scales

    return {
        "cube": spec_cube,
        "freqs": freqs,
        "geometry": {
            "inlines": volume.inline,
            "crosslines": volume.crossline,
            "time": volume.time,
        },
        "shape": {
            "il": n_il,
            "xl": n_xl,
            "t": n_t,
            "freq": n_freq
        }
    }