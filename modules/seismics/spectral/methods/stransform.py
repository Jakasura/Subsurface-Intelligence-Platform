def compute_stransform(volume, dt, config):

    import numpy as np

    # =========================================================
    # SAFE INPUT
    # =========================================================
    cube = np.asarray(volume.data).copy()
    n_il, n_xl, n_t = cube.shape

    # =========================================================
    # CONFIG (DATACLASS SAFE)
    # =========================================================
    k = getattr(config, "stran_k", 1.0)

    # adaptive window (mirip S-transform behavior)
    window = int(64 * k)
    overlap = 0.7

    # =========================================================
    # IMPORT STFT ENGINE
    # =========================================================
    from .stft import compute_stft

    # =========================================================
    # WRAP CONFIG (CONSISTENT OBJECT STYLE)
    # =========================================================
    class STFTConfig:
        pass

    cfg = STFTConfig()
    cfg.window = window
    cfg.overlap = overlap
    cfg.freq_min = config.freq_min
    cfg.freq_max = config.freq_max

    # =========================================================
    # CALL STFT (REUSE ENGINE)
    # =========================================================
    result = compute_stft(volume, dt, cfg)

    return result