def compute_mp(volume, dt, config):

    import numpy as np

    # =========================================================
    # SAFE INPUT
    # =========================================================
    cube = np.asarray(volume.data).copy()
    n_il, n_xl, n_t = cube.shape

    # =========================================================
    # CONFIG (SIMPLIFIED MP APPROX)
    # =========================================================
    window = getattr(config, "window", 32)
    overlap = getattr(config, "overlap", 0.9)

    # =========================================================
    # IMPORT STFT ENGINE
    # =========================================================
    from .stft import compute_stft

    # =========================================================
    # BUILD CONFIG OBJECT
    # =========================================================
    class STFTConfig:
        pass

    cfg = STFTConfig()
    cfg.window = window
    cfg.overlap = overlap
    cfg.freq_min = config.freq_min
    cfg.freq_max = config.freq_max

    # =========================================================
    # CALL STFT
    # =========================================================
    result = compute_stft(volume, dt, cfg)

    return result