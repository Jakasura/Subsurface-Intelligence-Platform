# -*- coding: utf-8 -*-
import numpy as np
from scipy.signal import hilbert
import dask.array as da
from .SignalProcess import SignalProcess as sp
from . import util

class ComplexTraceAttributes:
    """
    Compute Complex Trace Attributes for 3D seismic cube
    Methods:
        - envelope
        - instantaneous_phase
        - cosine_instantaneous_phase
        - relative_amplitude_change
        - amplitude_acceleration
        - instantaneous_frequency
        - instantaneous_bandwidth
        - dominant_frequency
        - frequency_change
        - sweetness
        - quality_factor
        - response_phase / frequency / amplitude / apparent_polarity
    """

    def __init__(self):
        pass

    # -------------------------
    # Helper methods
    # -------------------------
    def _compute_trace_hilbert(self, trace):
        """Hilbert transform for 1D trace"""
        analytic_signal = hilbert(trace)
        return analytic_signal

    def _compute_cube_hilbert(self, cube):
        """Hilbert transform for 3D cube using Dask"""
        cube_da = da.from_array(cube, chunks=(10,10,100))
        analytic_da = cube_da.map_blocks(lambda blk: hilbert(blk), dtype=cube.dtype)
        return analytic_da

    # -------------------------
    # Core attributes
    # -------------------------
    def envelope(self, cube):
        """Envelope of 3D cube"""
        analytic_da = self._compute_cube_hilbert(cube)
        result = da.absolute(analytic_da)
        return result.compute()

    def instantaneous_phase(self, cube):
        analytic_da = self._compute_cube_hilbert(cube)
        phase = da.rad2deg(da.angle(analytic_da))
        return phase.compute()

    def cosine_instantaneous_phase(self, cube):
        phase = self.instantaneous_phase(cube)
        return np.cos(np.deg2rad(phase))

    def relative_amplitude_change(self, cube):
        env = self.envelope(cube)
        env_prime = sp().first_derivative(env, axis=-1)
        return np.clip(env_prime / env, -1, 1)

    def amplitude_acceleration(self, cube):
        rac = self.relative_amplitude_change(cube)
        return sp().first_derivative(rac, axis=-1)

    def instantaneous_frequency(self, cube, sample_rate=4):
        fs = 1000 / sample_rate
        phase = self.instantaneous_phase(cube)
        phase = np.deg2rad(phase)
        phase = np.unwrap(phase, axis=-1)
        phase_prime = sp().first_derivative(phase, axis=-1)
        return np.abs(phase_prime / (2*np.pi) * fs)

    def instantaneous_bandwidth(self, cube):
        rac = self.relative_amplitude_change(cube)
        return np.abs(rac) / (2*np.pi)

    def dominant_frequency(self, cube, sample_rate=4):
        inst_freq = self.instantaneous_frequency(cube, sample_rate)
        inst_band = self.instantaneous_bandwidth(cube)
        return np.hypot(inst_freq, inst_band)

    def frequency_change(self, cube, sample_rate=4):
        inst_freq = self.instantaneous_frequency(cube, sample_rate)
        return sp().first_derivative(inst_freq, axis=-1)

    def sweetness(self, cube, sample_rate=4):
        inst_freq = self.instantaneous_frequency(cube, sample_rate)
        inst_freq[inst_freq<5] = 5
        env = self.envelope(cube)
        return env / inst_freq

    def quality_factor(self, cube, sample_rate=4):
        inst_freq = self.instantaneous_frequency(cube, sample_rate)
        rac = self.relative_amplitude_change(cube)
        return np.pi * inst_freq / rac

    # -------------------------
    # Response operations
    # -------------------------
    def _response_operation(self, env, data, compute_peak=True):
        troughs = util.local_events(env, comparator=np.less)
        troughs = np.cumsum(troughs, axis=-1)
        out = np.zeros_like(env)
        n_il, n_xl, _ = env.shape
        for i in range(n_il):
            for j in range(n_xl):
                ints = np.unique(troughs[i,j,:])
                for ii in ints:
                    idx = np.where(troughs[i,j,:]==ii)[0]
                    if len(idx) == 0:
                        continue
                    peak = idx[data[i,j,idx].argmax()] if compute_peak else idx[0]
                    out[i,j,idx] = data[i,j,peak]
        return out

    def response_phase(self, cube):
        env = self.envelope(cube)
        phase = self.instantaneous_phase(cube)
        return self._response_operation(env, phase)

    def response_frequency(self, cube, sample_rate=4):
        env = self.envelope(cube)
        inst_freq = self.instantaneous_frequency(cube, sample_rate)
        return self._response_operation(env, inst_freq)

    def response_amplitude(self, cube):
        env = self.envelope(cube)
        return self._response_operation(env, cube)

    def apparent_polarity(self, cube):
        env = self.envelope(cube)
        return self._response_operation(env, cube * np.sign(env), compute_peak=False)
