# -*- coding: utf-8 -*-
import numpy as np
from scipy.signal import hilbert
import dask.array as da

class EnvelopeAttribute:
    """
    Compute Envelope Attribute from 3D seismic cube
    """

    def __init__(self):
        pass

    def compute_trace(self, trace):
        """Compute envelope for 1D trace"""
        analytic_signal = hilbert(trace)
        return np.abs(analytic_signal)

    def compute_cube(self, cube):
        """
        Compute envelope for 3D cube (n_il, n_xl, n_samples)
        """
        # Pakai Dask untuk paralelisasi (besar cube aman)
        cube_da = da.from_array(cube, chunks=(10,10,100))
        env_da = cube_da.map_blocks(lambda block: np.abs(hilbert(block)), dtype=cube.dtype)
        return env_da.compute()
