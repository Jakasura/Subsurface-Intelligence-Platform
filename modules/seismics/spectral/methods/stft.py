def compute_event_surface(volume, config):

    import numpy as np
    from scipy.signal import hilbert
    from scipy.ndimage import gaussian_filter1d

    cube = np.asarray(volume.data, dtype=np.float32)

    # envelope
    env = np.abs(hilbert(cube, axis=2))

    # gradients
    gx = np.gradient(cube, axis=1)
    gy = np.gradient(cube, axis=0)
    gt = np.gradient(cube, axis=2)

    eps = 1e-6

    coherence = (gt**2) / (gx**2 + gy**2 + eps)
    energy = np.sqrt(gx**2 + gy**2 + gt**2)

    # 🔥 normalize BEFORE combine (IMPORTANT FIX)
    env = env / (np.max(env) + eps)
    coherence = coherence / (np.max(coherence) + eps)
    energy = energy / (np.max(energy) + eps)

    event = (
        config.event_weight_envelope * env +
        config.event_weight_coherence * coherence +
        config.event_weight_energy * energy
    )

    # smoothing (IMPORTANT FOR STABLE PICK)
    event = gaussian_filter1d(event, sigma=config.event_smooth_time, axis=2)
    event = gaussian_filter1d(event, sigma=config.event_smooth_space, axis=0)
    event = gaussian_filter1d(event, sigma=config.event_smooth_space, axis=1)

    # robust normalize (FIXED)
    event = event / (np.percentile(event, 99) + eps)

    return event

def compute_stft(volume, dt, config, event=None):

    import numpy as np
    from scipy.signal import stft
    from scipy.ndimage import gaussian_filter1d

    cube = np.asarray(volume.data, dtype=np.float32)
    n_il, n_xl, n_t = cube.shape

    nperseg = int(config.window)
    noverlap = int(nperseg * config.overlap)

    stft_kwargs = dict(
        fs=1.0 / dt,
        window="hann",
        nperseg=nperseg,
        noverlap=noverlap,
        boundary="zeros",
        padded=True
    )

    # freq axis
    f, _, _ = stft(cube[0, 0], **stft_kwargs)
    f_mask = (f >= config.freq_min) & (f <= config.freq_max)
    f_sel = f[f_mask]
    n_freq = len(f_sel)

    spec = np.zeros((n_il, n_xl, n_t, n_freq), dtype=np.float32)

    # normalize event influence (IMPORTANT FIX)
    if event is not None:
        event = event / (np.percentile(event, 99) + 1e-6)

    for il in range(n_il):
        for xl in range(n_xl):

            trace = cube[il, xl]

            # 🔥 SOFT EVENT INJECTION (NOT MASKING!)
            if event is not None:
                w = event[il, xl]
                trace = trace * (1.0 + config.event_window_influence * w)

            _, _, Zxx = stft(trace, **stft_kwargs)
            Zxx = np.abs(Zxx[f_mask])

            t_src = np.linspace(0, n_t - 1, Zxx.shape[1])
            t_dst = np.arange(n_t)

            trace_out = np.zeros((n_t, n_freq), dtype=np.float32)

            for j in range(n_freq):
                trace_out[:, j] = np.interp(t_dst, t_src, Zxx[j])

            spec[il, xl] = trace_out

    # spatial coherence (keep seismic continuity)
    for fi in range(n_freq):
        spec[:, :, :, fi] = gaussian_filter1d(spec[:, :, :, fi], 0.6, axis=0)
        spec[:, :, :, fi] = gaussian_filter1d(spec[:, :, :, fi], 0.6, axis=1)

    # normalize
    spec = np.sqrt(np.maximum(spec, 0))
    spec /= (np.percentile(spec, 99) + 1e-12)
    spec = np.tanh(spec * 2.0)

    return {
        "cube": spec,
        "freqs": f_sel
    }

def extract_frequency_volume(spectral_cube, freqs, target_freq):

    import numpy as np

    idx = np.argmin(np.abs(freqs - target_freq))
    return spectral_cube[:, :, :, idx]

def build_rgb_volumes(spectral_result, f1, f2, f3):

    cube = spectral_result["cube"]
    freqs = spectral_result["freqs"]

    def pick(f):
        idx = np.argmin(np.abs(freqs - f))
        return cube[:, :, :, idx]

    V1 = pick(f1)
    V2 = pick(f2)
    V3 = pick(f3)

    return V1, V2, V3