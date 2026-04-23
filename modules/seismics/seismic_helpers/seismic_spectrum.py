import numpy as np
import plotly.graph_objects as go

# =====================================================
# CORE FFT FUNCTION
# =====================================================
def compute_frequency_spectrum(trace, dt=0.004, smooth_window=10):

    trace = np.asarray(trace)
    trace = trace - np.mean(trace)

    n = len(trace)

    # Windowing
    window = np.hanning(n)
    trace = trace * window

    # FFT
    spec = np.fft.fft(trace) / n
    freq = np.fft.fftfreq(n, d=dt)

    # One-sided
    mask = freq >= 0
    freq = freq[mask]
    spec = np.abs(spec[mask])

    # Optional amplitude correction
    if len(spec) > 2:
        spec[1:-1] *= 2

    # Smoothing
    if smooth_window and smooth_window > 1:
        win = np.ones(smooth_window) / smooth_window
        spec = np.convolve(spec, win, mode="same")

    return freq, spec


# =====================================================
# 2D SLICE SPECTRUM
# =====================================================
def spectrum_from_slice(cube, slice_type, slice_index, dt):
    """
    Compute frequency spectrum for a slice.
    Supports 3D cube ('Inline', 'Crossline') and 2D cube ('Line')
    """
    import numpy as np
    from scipy.fft import rfft, rfftfreq

    # 2D case
    if slice_type == "Line":
        trace = cube[0, slice_index, :]  # ambil baris pertama atau sesuai slice_index
        spec = np.abs(rfft(trace))
        freq = rfftfreq(len(trace), dt)
        return freq, spec

    # 3D cases
    elif slice_type == "Inline":
        slice_ = cube[slice_index, :, :]  # shape (n_xl, n_t)
    elif slice_type == "Crossline":
        slice_ = cube[:, slice_index, :]  # shape (n_il, n_t)
    else:
        raise ValueError("Frequency spectrum only valid for Inline/Crossline slices")

    # average all traces in the slice
    spec = np.abs(rfft(slice_, axis=1)).mean(axis=0)
    freq = rfftfreq(slice_.shape[1], dt)
    return freq, spec

# =====================================================
# WHOLE CUBE SPECTRUM
# =====================================================

def spectrum_from_cube(
    cube,
    dt=0.004,
    smooth_window=10
):
    """
    Compute frequency spectrum from whole seismic volume.
    """

    if cube.ndim == 2:
        # Already (trace, time)
        trace = np.mean(cube, axis=0)

    elif cube.ndim == 3:
        cube_t = np.transpose(cube, (2, 1, 0))
        trace = np.mean(cube_t, axis=(1, 2))

    else:
        raise ValueError(f"Unsupported cube dimension: {cube.shape}")

    return compute_frequency_spectrum(
        trace,
        dt=dt,
        smooth_window=smooth_window
    )

# =====================================================
# FREQUENCY SPECTRUM VIEWER
# =====================================================
def plot_frequency_spectrum(freq, spec, label=None, show_dominant=True):

    freq = np.asarray(freq)
    spec = np.asarray(spec)

    fig = go.Figure()

    # Main spectrum line
    fig.add_trace(go.Scatter(
        x=freq,
        y=spec,
        mode="lines",
        name=label
    ))

    # =====================================================
    # DOMINANT FREQUENCY DETECTION
    # =====================================================
    if show_dominant:

        # Ignore DC (0 Hz)
        mask = freq > 0

        if np.any(mask):
            freq_sub = freq[mask]
            spec_sub = spec[mask]

            idx = np.argmax(spec_sub)

            f_dom = freq_sub[idx]
            amp_dom = spec_sub[idx]

            # Vertical line
            fig.add_vline(
                x=f_dom,
                line_width=2,
                line_dash="dash",
                annotation_text=f"{f_dom:.2f} Hz",
                annotation_position="top"
            )

            # Marker point
            fig.add_trace(go.Scatter(
                x=[f_dom],
                y=[amp_dom],
                mode="markers",
                marker=dict(size=10),
                name="Dominant Frequency"
            ))

    fig.update_layout(
        xaxis_title="Frequency (Hz)",
        yaxis_title="Amplitude",
        height=450
    )

    return fig

    
# =====================================================
# DOMINANT FREQUENCY DETECTION
# =====================================================

def detect_dominant_frequency(freq, spec, fmin=0.0, fmax=None):
    """
    Detect dominant frequency from amplitude spectrum.

    Parameters
    ----------
    freq : 1D frequency array
    spec : 1D amplitude spectrum
    fmin : minimum frequency to consider (Hz)
    fmax : maximum frequency to consider (Hz)

    Returns
    -------
    f_dom : dominant frequency (Hz)
    amp_dom : amplitude at dominant frequency
    """

    freq = np.asarray(freq)
    spec = np.asarray(spec)

    if fmax is None:
        fmax = freq.max()

    # mask frequency range
    mask = (freq >= fmin) & (freq <= fmax)

    if not np.any(mask):
        return None, None

    freq_sub = freq[mask]
    spec_sub = spec[mask]

    idx = np.argmax(spec_sub)

    f_dom = freq_sub[idx]
    amp_dom = spec_sub[idx]

    return f_dom, amp_dom


import numpy as np


# =====================================================
# SPECTRAL CENTROID
# =====================================================
def compute_spectral_centroid(freq, spec, fmin=0.0):
    mask = freq >= fmin
    freq = freq[mask]
    spec = spec[mask]

    if np.sum(spec) == 0:
        return None

    return np.sum(freq * spec) / np.sum(spec)


# =====================================================
# RMS FREQUENCY
# =====================================================
def compute_rms_frequency(freq, spec, fmin=0.0):
    mask = freq >= fmin
    freq = freq[mask]
    spec = spec[mask]

    if np.sum(spec) == 0:
        return None

    return np.sqrt(np.sum(freq**2 * spec) / np.sum(spec))


# =====================================================
# -3 dB BANDWIDTH
# =====================================================
def compute_bandwidth(freq, spec, fmin=0.0):

    mask = freq >= fmin
    freq = freq[mask]
    spec = spec[mask]

    if len(spec) == 0:
        return None, None

    peak = np.max(spec)
    threshold = peak * 0.707  # -3 dB

    valid = spec >= threshold

    if not np.any(valid):
        return None, None

    f_low = freq[valid][0]
    f_high = freq[valid][-1]

    return f_low, f_high


# =====================================================
# VERTICAL RESOLUTION
# =====================================================
def estimate_vertical_resolution(velocity, dominant_freq):

    if dominant_freq is None or dominant_freq == 0:
        return None

    return velocity / (4 * dominant_freq)


def analyze_spectrum(freq, spec, fmin=1.0):

    f_dom, amp_dom = detect_dominant_frequency(freq, spec, fmin)
    centroid = compute_spectral_centroid(freq, spec, fmin)
    rms_freq = compute_rms_frequency(freq, spec, fmin)
    f_low, f_high = compute_bandwidth(freq, spec, fmin)

    return {
        "dominant_freq": f_dom,
        "dominant_amp": amp_dom,
        "centroid": centroid,
        "rms": rms_freq,
        "bw_low": f_low,
        "bw_high": f_high
    }
