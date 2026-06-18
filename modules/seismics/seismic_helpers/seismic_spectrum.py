import numpy as np
import plotly.graph_objects as go
from scipy.fft import rfft, rfftfreq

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
def spectrum_from_slice_backup(cube, slice_type, slice_index, dt):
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

def spectrum_from_slice(
    cube,
    slice_type,
    slice_index,
    dt,
    window="None",
    spectrum_type="Amplitude"
):

    # =====================================
    # Window Function
    # =====================================
    def apply_window(data):
        if window == "Hanning":
            return data * np.hanning(data.shape[-1])
        elif window == "Hamming":
            return data * np.hamming(data.shape[-1])
        elif window == "Blackman":
            return data * np.blackman(data.shape[-1])
        else:
            return data

    # =====================================
    # Spectrum conversion
    # =====================================
    def convert_spectrum(spec):
        amp = np.abs(spec)
        if spectrum_type == "Power":
            return amp ** 2
        elif spectrum_type == "dB":
            return 20 * np.log10(amp + 1e-12)
        else:
            return amp

    # =====================================
    # 2D Line
    # =====================================
    if slice_type == "Line":
        trace = cube[0, slice_index, :]
        trace = apply_window(trace)
        fft = rfft(trace)
        spec = convert_spectrum(fft)
        freq = rfftfreq(len(trace), dt)
        return freq, spec

    elif slice_type == "Inline":
        slice_ = cube[slice_index, :, :]

    elif slice_type == "Crossline":
        slice_ = cube[:, slice_index, :]

    else:
        raise ValueError("Invalid slice type")

    slice_ = apply_window(slice_)
    fft = rfft(slice_, axis=1)
    spec = convert_spectrum(fft)
    spec = np.mean(spec, axis=0)
    freq = rfftfreq(slice_.shape[1], dt)

    return freq, spec

# =====================================================
# WHOLE CUBE SPECTRUM
# =====================================================
def spectrum_from_cube_backup(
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

def spectrum_from_cube(
    cube,
    dt=0.004,
    smooth_window=10,
    window="None",
    spectrum_type="Amplitude"
):

    # =====================================
    # Prepare average trace
    # =====================================
    if cube.ndim == 2:
        trace = np.nanmean(cube, axis=0)
    elif cube.ndim == 3:
        trace = np.nanmean(cube, axis=(0,1))
    else:
        raise ValueError(f"Unsupported cube dimension: {cube.shape}")

    # =====================================
    # Apply FFT Window
    # =====================================
    if window == "Hanning":
        trace = trace * np.hanning(len(trace))
    elif window == "Hamming":
        trace = trace * np.hamming(len(trace))
    elif window == "Blackman":
        trace = trace * np.blackman(len(trace))

    # =====================================
    # FFT
    # =====================================
    fft = np.fft.rfft(trace)
    freq = np.fft.rfftfreq(len(trace), dt)
    spec = np.abs(fft)

    # =====================================
    # Spectrum conversion
    # =====================================
    if spectrum_type == "Power":
        spec = spec ** 2
    elif spectrum_type == "dB":
        spec = 20 * np.log10(spec + 1e-12)

    # =====================================
    # Optional smoothing
    # =====================================
    if smooth_window and smooth_window > 1:
        kernel = np.ones(smooth_window) / smooth_window
        spec = np.convolve(
            spec,
            kernel,
            mode="same"
        )

    return freq, spec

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
def estimate_vertical_resolution(
    velocity,
    dominant_freq
):

    if not dominant_freq:
        return None

    wavelength = velocity / dominant_freq
    return wavelength / 4

def estimate_tuning_thickness(
    velocity,
    dominant_freq
):

    if not dominant_freq:
        return None

    wavelength = velocity / dominant_freq
    tuning = wavelength / 4

    return tuning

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

def compute_peak_frequency(freq, spec):

    if len(freq) == 0:
        return None, None

    idx = np.argmax(spec)
    return (freq[idx], spec[idx])

def compute_spectral_flatness(spec):

    spec = np.asarray(spec)
    spec = spec[spec > 0]
    if len(spec)==0:
        return None

    geometric = np.exp(np.mean(np.log(spec)))
    arithmetic = np.mean(spec)

    return geometric / arithmetic

def compute_frequency_rolloff(
    freq,
    spec,
    roll_percent=0.85
):

    energy = spec ** 2
    cumulative = np.cumsum(energy)
    total = cumulative[-1]
    threshold = total * roll_percent
    idx = np.where(cumulative >= threshold)[0]
    if len(idx)==0:
        return None

    return freq[idx[0]]

def compute_frequency_spread(freq, spec):

    centroid = compute_spectral_centroid(freq, spec, fmin=1)
    if centroid is None:
        return None
    numerator = np.sum(spec * (freq-centroid)**2)
    denominator = np.sum(spec)
    if denominator==0:
        return None
    
    return np.sqrt(numerator/denominator)

def compute_band_energy(
    freq,
    spec,
    low_limit,
    high_limit
):

    mask = ((freq>=low_limit) & (freq<=high_limit))
    if not np.any(mask):
        return 0

    energy = np.sum(spec[mask]**2)
    total = np.sum(spec**2)

    if total==0:
        return 0

    return (energy / total) * 100

def classify_frequency_band(
    low,
    mid,
    high
):

    values = {
        "LOW":low,
        "MID":mid,
        "HIGH":high
    }


    return max(values, key=values.get)