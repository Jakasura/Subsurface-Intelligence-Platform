import numpy as np

def amplitude_similarity(trace, seed_amp, window):
    diff = np.abs(window - seed_amp)
    return np.argmin(diff), np.min(diff)