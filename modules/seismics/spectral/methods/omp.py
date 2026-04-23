def compute_omp(volume, dt, config):

    import numpy as np

    cube = np.asarray(volume.data, dtype=np.float32)
    n_il, n_xl, n_t = cube.shape

    freqs = np.linspace(config.freq_min, config.freq_max, config.omp_freq_bands)

    t = np.arange(n_t) * dt
    centers = np.arange(0, n_t, max(1, n_t // config.omp_time_atoms))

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
    # ATOM GENERATOR
    # =====================================
    def make_atom(f, c):
        x = t - c * dt
        sigma = (1.0 / (f + 1e-6)) * config.omp_sigma_decay

        env = np.exp(-(x**2) / (2 * sigma**2))

        if config.omp_atom_type == "ricker":
            pi2 = (np.pi * f * x)**2
            osc = (1 - 2*pi2) * np.exp(-pi2)

        elif config.omp_atom_type == "morlet":
            osc = np.cos(2 * np.pi * f * x) * env

        else:
            osc = np.cos(2 * np.pi * f * x)

        atom = env * osc
        atom /= (np.linalg.norm(atom) + 1e-12)
        return atom.astype(np.float32)

    # =====================================
    # ATOM BANK
    # =====================================
    atom_bank = np.array([
        np.array([make_atom(f, c) for c in centers])
        for f in freqs
    ], dtype=np.float32)

    spec = np.zeros((n_il, n_xl, n_t, len(freqs)), dtype=np.float32)

    cube_n = cube / (np.std(cube) + 1e-12)

    # =====================================
    # MAIN LOOP
    # =====================================
    for il in range(n_il):
        for xl in range(n_xl):

            trace = cube_n[il, xl].astype(np.float32)

            # =====================================================
            # V6 FIX A: SAFE STRUCTURE COHERENCE (NO BLEEDING)
            # =====================================================
            left  = cube_n[il, xl-1] if xl > 0 else trace
            right = cube_n[il, xl+1] if xl < n_xl-1 else trace
            up    = cube_n[il-1, xl] if il > 0 else trace
            down  = cube_n[il+1, xl] if il < n_il-1 else trace

            spatial_mix = (
                0.50 * trace +
                0.15 * left +
                0.15 * right +
                0.10 * up +
                0.10 * down
            )

            # vertical preservation boost (IMPORTANT FIX)
            trace = 0.85 * trace + 0.15 * spatial_mix

            trace_norm = np.linalg.norm(trace) + 1e-12

            trace_result = np.zeros((n_t, len(freqs)), dtype=np.float32)

            # =====================================
            # FREQUENCY LOOP
            # =====================================
            for f_idx, atoms in enumerate(atom_bank):

                residual = trace.copy()

                # =====================================================
                # V6 FIX B: VERTICAL COHERENCE (SAFE)
                # =====================================================
                if il > 0:
                    vertical = spec[il-1, xl][:, f_idx]
                    residual = 0.8 * residual + 0.2 * vertical

                recon = np.zeros(n_t, dtype=np.float32)

                for _ in range(config.omp_iterations):

                    # CLEAN OMP SCORE (NO SPATIAL MULTIPLY!)
                    scores = atoms @ residual

                    best_idx = int(np.argmax(np.abs(scores)))
                    atom = atoms[best_idx]
                    coeff = scores[best_idx]

                    if not config.omp_phase_preserve:
                        coeff = np.abs(coeff)

                    recon += coeff * atom
                    residual -= config.omp_residual_alpha * coeff * atom

                    # threshold
                    if config.omp_threshold_mode == "adaptive":
                        thr = np.clip(
                            config.omp_threshold,
                            config.omp_threshold_min,
                            config.omp_threshold_max
                        )
                    else:
                        thr = config.omp_threshold

                    if np.linalg.norm(residual) / trace_norm < thr:
                        break

                # frequency weighting (unchanged but stable)
                f_norm = (freqs[f_idx] - config.freq_min) / (config.freq_max - config.freq_min + 1e-12)
                f_weight = (f_norm + config.omp_freq_epsilon) ** config.omp_freq_balance

                trace_result[:, f_idx] = recon * f_weight

            # =====================================
            # V6 FIX C: SOFT COHERENCE (NO OVER-LOCKING)
            # =====================================
            if xl > 0:
                trace_result = (
                    (1 - config.omp_trace_blending) * trace_result +
                    config.omp_trace_blending * spec[il, xl-1]
                )

            if il > 0:
                trace_result = (
                    0.92 * trace_result +
                    0.08 * spec[il-1, xl]
                )

            spec[il, xl] = trace_result

    # =====================================
    # V6 FIX D: EDGE-PRESERVING SMOOTHING
    # =====================================
    grad_il = np.gradient(spec, axis=0)
    grad_xl = np.gradient(spec, axis=1)

    spec -= config.omp_lateral_smooth * (
        0.55 * grad_il + 0.45 * grad_xl
    )

    # =====================================
    # COHERENCE BOOST (SAFE CLAMPED)
    # =====================================
    if config.omp_coherence_boost > 0:
        spec *= (1 + config.omp_coherence_boost * np.tanh(np.abs(spec)))

    # =====================================
    # NORMALIZATION
    # =====================================
    p99 = np.percentile(np.abs(spec), 99.5)
    spec = spec / (p99 + 1e-6)

    return {
        "cube": spec,
        "freqs": freqs,
        "geometry": {
            "inlines": geo_il,
            "crosslines": geo_xl,
            "time": volume.time,
        },
        "shape": {
            "il": n_il,
            "xl": n_xl,
            "t": n_t,
            "freq": len(freqs)
        }
    }