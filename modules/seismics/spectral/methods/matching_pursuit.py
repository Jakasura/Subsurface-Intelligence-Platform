def compute_mp(volume, dt, config):

    import numpy as np

    cube = np.asarray(volume.data, dtype=np.float32)
    n_il, n_xl, n_t = cube.shape

    # =====================================
    # CONFIG PARAM
    # =====================================
    freq_min = config.freq_min
    freq_max = config.freq_max
    mp_decay = config.mp_decay
    n_freq = config.mp_freq_bands
    max_iter = config.mp_iterations
    threshold = np.clip(config.mp_threshold, 0.01, 0.5)
    balance = config.mp_freq_balance
    mp_sigma_decay = config.mp_sigma_decay
    atom_type = config.mp_atom_type.lower()
    if atom_type not in ["gabor", "ricker", "morlet"]:
        atom_type = "gabor"
    freqs = np.linspace(freq_min, freq_max, n_freq)

    t = np.arange(n_t) * dt
    centers = np.arange(0, n_t, 1)

    # =========================================================
    # ORIGINAL GEOMETRY (KEY FIX)
    # =========================================================
    geo_il = volume.inline
    geo_xl = volume.crossline
    geo_t  = volume.time

    geo_il = np.asarray(geo_il)
    geo_xl = np.asarray(geo_xl)
    geo_t  = np.asarray(geo_t)

    # =====================================
    # BUILD ATOMS
    # =====================================
    atom_bank = []

    for f in freqs:

        atoms_f = []

        # 🔥 sigma controlled by UI
        sigma = (1.0 / f) * mp_decay * mp_sigma_decay

        for c in centers:

            tc = c * dt
            x = t - tc

            g = np.exp(-(x**2) / (2 * sigma**2))

            if atom_type  == "ricker":
                pi2 = (np.pi * f * x)**2
                atom = (1 - 2*pi2) * np.exp(-pi2)
            elif atom_type  == "morlet":
                atom = np.exp(-(x**2) / (2 * sigma**2)) * np.cos(2 * np.pi * f * x)
            else:
                atom = g * np.cos(2 * np.pi * f * x)

            atom /= (np.linalg.norm(atom) + 1e-12)
            atoms_f.append(atom.astype(np.float32))

        atom_bank.append(np.stack(atoms_f))

    # =====================================
    # OUTPUT
    # =====================================
    spec_cube = np.zeros((n_il, n_xl, n_t, n_freq), dtype=np.float32)
    global_std = np.std(cube) + 1e-12

    # =====================================
    # MAIN LOOP
    # =====================================
    for il in range(n_il):
        for xl in range(n_xl):

            trace = cube[il, xl] / global_std
            trace_norm = np.linalg.norm(trace) + 1e-12

            trace_result = np.zeros((n_t, n_freq), dtype=np.float32)

            for f_idx in range(n_freq):

                atoms = atom_bank[f_idx]
                residual = trace.copy()
                recon = np.zeros(n_t, dtype=np.float32)

                for _ in range(max_iter):

                    scores = atoms @ residual
                    best_idx = int(np.argmax(np.abs(scores)))

                    atom = atoms[best_idx]
                    coeff = scores[best_idx]

                    # 🔥 phase control
                    if not config.mp_phase_preserve:
                        coeff = np.abs(coeff)

                    recon += coeff * atom

                    # 🔥 residual control
                    residual -= config.mp_residual_alpha * coeff * atom
                    if np.linalg.norm(residual) / trace_norm < threshold:
                        break

                # =====================================
                # 🔥 freq balancing (UPDATED)
                # =====================================
                if config.mp_freq_normalized:
                    f_norm = (freqs[f_idx] - freq_min) / (freq_max - freq_min + 1e-12)
                else:
                    f_norm = freqs[f_idx] / (freq_max + 1e-12)

                # epsilon untuk stabilisasi low freq
                f_norm = f_norm + config.mp_freq_epsilon

                w = f_norm ** balance

                recon *= w
                trace_result[:, f_idx] = recon

            # =====================================
            # 🔥 TRACE BLENDING
            # =====================================
            if xl > 0:
                alpha = config.mp_trace_blending
                trace_result = (
                    (1 - alpha) * trace_result +
                    alpha * spec_cube[il, xl-1]
                )

            spec_cube[il, xl] = trace_result

    # =====================================
    # 🔥 LATERAL SMOOTHING
    # =====================================
    lat = config.mp_lateral_smooth

    spec_cube = (
        (1 - 2*lat) * spec_cube +
        lat * np.roll(spec_cube, 1, axis=0) +
        lat * np.roll(spec_cube, 1, axis=1)
    )

    # =====================================
    # 🔥 COHERENCE BOOST
    # =====================================
    if config.mp_coherence_boost > 0:
        coh = np.abs(spec_cube)
        spec_cube *= (1 + config.mp_coherence_boost * coh)

    # =====================================
    # GLOBAL NORMALIZATION
    # =====================================
    p99 = np.percentile(np.abs(spec_cube), 99.5)
    spec_cube /= (p99 + 1e-6)

    return {
        "cube": spec_cube,
        "freqs": freqs,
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