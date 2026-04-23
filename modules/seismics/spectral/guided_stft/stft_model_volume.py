# stft_modul_volume.py
from dataclasses import dataclass
import numpy as np

@dataclass
class STFTVolume:
    data: np.ndarray        # (IL, XL, T, F)
    inline: np.ndarray
    crossline: np.ndarray
    time: np.ndarray
    freqs: np.ndarray

    def get_freq(self, f):
        idx = int(np.argmin(np.abs(self.freqs - f)))
        return self.data[..., idx]