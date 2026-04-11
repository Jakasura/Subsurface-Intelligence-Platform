import numpy as np
from dataclasses import dataclass

# =========================================================
# BASE VOLUME (FIXED)
# =========================================================
@dataclass
class SeismicVolume:
    data: np.ndarray
    inline: np.ndarray
    crossline: np.ndarray
    time: np.ndarray

    # =====================================================
    # GEOMETRY ACCESSOR (STANDARDIZED)
    # =====================================================
    def get_geometry(self):
        return {
            "inlines": self.inline,
            "crosslines": self.crossline,
            "times": self.time
        }

    def index_to_value(self, il=None, xl=None, t=None):
        return {
            "il": None if il is None else self.inline[il],
            "xl": None if xl is None else self.crossline[xl],
            "t": None if t is None else self.time[t],
        }

    def value_to_index(self, il=None, xl=None, t=None):
        return {
            "il": None if il is None else int(np.argmin(np.abs(self.inline - il))),
            "xl": None if xl is None else int(np.argmin(np.abs(self.crossline - xl))),
            "t": None if t is None else int(np.argmin(np.abs(self.time - t))),
        }

    # =====================================================
    # INIT SAFE CONVERSION
    # =====================================================
    def __post_init__(self):

        self.data = np.asarray(self.data).copy()

        # FORCE 1D FLOAT INT SAFE
        self.inline = np.asarray(self.inline).astype(float).copy()
        self.crossline = np.asarray(self.crossline).astype(float).copy()
        self.time = np.asarray(self.time).astype(float).copy()

        # SAFETY CHECK: avoid scalar / empty
        if self.inline.ndim == 0:
            self.inline = np.arange(self.data.shape[0])

        if self.crossline.ndim == 0:
            self.crossline = np.arange(self.data.shape[1])

        if self.time.ndim == 0:
            self.time = np.arange(self.data.shape[2])

        self._validate()

    # =====================================================
    # VALIDATION (STRICT BUT SAFE)
    # =====================================================
    def _validate(self):

        if self.data.ndim != 3:
            raise ValueError(f"SeismicVolume must be 3D, got {self.data.shape}")

        il, xl, t = self.data.shape

        if len(self.inline) != il:
            raise ValueError(
                f"Inline mismatch: data={il}, inline={len(self.inline)}"
            )

        if len(self.crossline) != xl:
            raise ValueError(
                f"Crossline mismatch: data={xl}, crossline={len(self.crossline)}"
            )

        if len(self.time) != t:
            raise ValueError(
                f"Time mismatch: data={t}, time={len(self.time)}"
            )

    # =====================================================
    # INLINE SLICE
    # =====================================================
    def get_inline(self, i):
        return self.data[i, :, :]

    # =====================================================
    # CROSSLINE SLICE
    # =====================================================
    def get_crossline(self, i):
        return self.data[:, i, :]

    # =====================================================
    # TIME SLICE
    # =====================================================
    def get_timeslice(self, i):
        return self.data[:, :, i]

    # =====================================================
    # SAFE NORMALIZER (FOR PIPELINE USE)
    # =====================================================
    def sanitize(self):
        """
        Ensures data consistency without breaking geometry
        """
        self.data = np.asarray(self.data).copy()

        self.inline = np.asarray(self.inline).copy()
        self.crossline = np.asarray(self.crossline).copy()
        self.time = np.asarray(self.time).copy()

        return self

# =========================================================
# SPECTRAL VOLUME (FIXED)
# =========================================================
@dataclass
class SpectralVolume:
    data: np.ndarray
    inline: np.ndarray
    crossline: np.ndarray
    time: np.ndarray
    freqs: np.ndarray

    def __post_init__(self):
        self.data = np.asarray(self.data)
        self.inline = np.asarray(self.inline)
        self.crossline = np.asarray(self.crossline)
        self.time = np.asarray(self.time)
        self.freqs = np.asarray(self.freqs)

        # 🔥 CRITICAL SAFETY
        if self.data.ndim != 4:
            raise ValueError(f"SpectralVolume must be 4D, got {self.data.shape}")

    def get_freq_by_value(self, f):
        idx = int(np.argmin(np.abs(self.freqs - f)))
        return self.data[..., idx]

    def geometry(self):
        return {
            "inlines": self.inline,
            "crosslines": self.crossline,
            "time": self.time
        }


# =========================================================
# RGB VOLUME (FIXED)
# =========================================================
@dataclass
class RGBVolume:
    data: np.ndarray  # (IL, XL, T, 3)
    inline: np.ndarray
    crossline: np.ndarray
    time: np.ndarray

    def __post_init__(self):
        self.data = np.asarray(self.data).copy()
        self.inline = np.asarray(self.inline).copy()
        self.crossline = np.asarray(self.crossline).copy()
        self.time = np.asarray(self.time).copy()