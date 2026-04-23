# -*- coding: utf-8 -*-
"""
Signal processing attributes for 3D seismic cube
Auto-compute Dask arrays to Numpy for 3D plotting
"""

import dask.array as da
import numpy as np
from scipy import ndimage as ndi
from scipy import signal
from . import util


class SignalProcess:
    def __init__(self, auto_compute=False):
        """
        Parameters
        ----------
        auto_compute : bool
            Jika True, method akan mengembalikan Numpy array siap plot.
            Jika False, tetap mengembalikan Dask Array.
        """
        self.auto_compute = auto_compute

    # ==========================
    # Helper: compute if needed
    # ==========================
    def _maybe_compute(self, result):

        import dask.array as da

        if self.auto_compute and isinstance(result, da.Array):

            return result.compute()

        return result


    # ==========================
    # Array Preparation
    # ==========================
    def create_array(self, darray, kernel=None, preview=None):

        if not isinstance(darray, da.core.Array):

            darray = da.from_array(
                darray,
                chunks=(32,32,128)
            )

        return darray

    # ==========================
    # Attributes
    # ==========================
    def first_derivative(self, darray, axis=-1):
        kernel = (3, 3, 3)
        axes = [ax for ax in range(darray.ndim) if ax != axis]
        darray = self.create_array(darray, kernel)

        # 1D derivative along axis
        result = darray.map_blocks(ndi.correlate1d,
                                   weights=[-0.5, 0, 0.5],
                                   axis=axis, dtype=darray.dtype)
        # Smooth along other axes
        result = result.map_blocks(ndi.correlate1d,
                                   weights=[0.178947, 0.642105, 0.178947],
                                   axis=axes[0], dtype=darray.dtype)
        result = result.map_blocks(ndi.correlate1d,
                                   weights=[0.178947, 0.642105, 0.178947],
                                   axis=axes[1], dtype=darray.dtype)

        result = da.where(da.isnan(result), 0, result)
        return self._maybe_compute(result)

    def second_derivative(self, darray, axis=-1):
        kernel = (5, 5, 5)
        axes = [ax for ax in range(darray.ndim) if ax != axis]
        darray = self.create_array(darray, kernel)

        result0 = darray.map_blocks(
            ndi.correlate1d,
            weights=[0.232905, 0.002668, -0.471147, 0.002668, 0.232905],
            axis=axis, dtype=darray.dtype)
        result1 = result0.map_blocks(
            ndi.correlate1d,
            weights=[0.030320, 0.249724, 0.439911, 0.249724, 0.030320],
            axis=axes[0], dtype=darray.dtype)
        result2 = result1.map_blocks(
            ndi.correlate1d,
            weights=[0.030320, 0.249724, 0.439911, 0.249724, 0.030320],
            axis=axes[1], dtype=darray.dtype)
        result = util.trim_dask_array(result2, kernel)
        result = da.where(da.isnan(result), 0, result)
        return self._maybe_compute(result)

    def rms(self, darray, kernel=(1, 1, 9)):
        def operation(chunk, kernel):
            x = util.extract_patches(chunk, kernel)
            out = np.sqrt(np.mean(x ** 2, axis=(-3, -2, -1)))
            return out

        darray = self.create_array(darray, kernel)
        result = darray.map_blocks(operation, kernel=kernel, dtype=darray.dtype, chunks=darray.chunks)

        result = da.where(da.isnan(result), 0, result)
        return self._maybe_compute(result)

    def gradient_magnitude(self, darray, sigmas=(1, 1, 1)):
        kernel = tuple(2 * (4 * np.array(sigmas) + 0.5).astype(int) + 1)
        darray = self.create_array(darray, kernel)
        result = darray.map_blocks(ndi.gaussian_gradient_magnitude, sigma=sigmas, dtype=darray.dtype)

        result = da.where(da.isnan(result), 0, result)
        return self._maybe_compute(result)

    def reflection_intensity(self, darray, kernel=(1, 1, 9)):
        def operation(chunk, kernel):
            x = util.extract_patches(chunk, (1, 1, kernel[-1]))
            out = np.trapz(x).reshape(x.shape[:3])
            return out

        darray = self.create_array(darray, kernel)
        result = darray.map_blocks(operation, kernel=kernel, dtype=darray.dtype, chunks=darray.chunks)
        result = da.where(da.isnan(result), 0, result)
        return self._maybe_compute(result)

    def phase_rotation(self, darray, rotation):
        phi = np.deg2rad(rotation)
        kernel = (1, 1, 25)
        darray = self.create_array(darray, kernel)
        analytical_trace = darray.map_blocks(signal.hilbert, dtype=darray.dtype)
        result = analytical_trace.real * da.cos(phi) - analytical_trace.imag * da.sin(phi)

        result = da.where(da.isnan(result), 0, result)
        return self._maybe_compute(result)
