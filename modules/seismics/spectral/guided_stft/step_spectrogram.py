import numpy as np
import streamlit as st
import plotly.graph_objects as go

from .show_seismic import show_seismic


def show_trace_spectrogram(spec_full, freqs, dt):

    n_samples = spec_full.shape[1]

    times = np.arange(n_samples) * dt * 1000  # ms

    # 🔥 FIX ORIENTATION
    z = np.log1p(spec_full).T   # (time, freq)

    vmin = np.percentile(z, 5)
    vmax = np.percentile(z, 99)

    fig = go.Figure(go.Heatmap(
        z=z,
        x=freqs,   # freq horizontal
        y=times,   # time vertical
        colorscale="Turbo",
        zmin=vmin,
        zmax=vmax,
        zsmooth="best"
    ))

    fig.update_layout(
        title="Spectrogram Panel",
        xaxis_title="Frequency (Hz)",
        yaxis_title="Time (ms)",
        height=700
    )

    fig.update_yaxes(autorange="reversed")

    st.plotly_chart(fig, use_container_width=True)


def compute_full_spectrogram(trace, dt, config, event_idx=None):

    import numpy as np
    from scipy.ndimage import gaussian_filter

    n = len(trace)

    # =========================
    # WINDOW SIZE
    # =========================
    win_samples = int(config.stft_window_ms / (dt * 1000))
    win_samples = max(7, win_samples)

    half_w = win_samples // 2

    # =========================
    # FFT
    # =========================
    nfft = max(config.stft_nfft, 2 ** int(np.ceil(np.log2(win_samples))))
    freqs = np.fft.rfftfreq(nfft, d=dt)

    spec = np.zeros((len(freqs), n), dtype=np.float32)

    # =========================
    # SLIDING WINDOW
    # =========================
    for i in range(n):

        start = i - half_w
        end   = i + half_w

        window = np.zeros(win_samples)

        s = max(0, start)
        e = min(n, end)

        w_start = s - start
        w_end = w_start + (e - s)

        window[w_start:w_end] = trace[s:e]

        # taper
        window *= np.hanning(win_samples)

        # normalize
        window /= (np.linalg.norm(window) + 1e-8)

        fft = np.fft.rfft(window, n=nfft)
        spec[:, i] = np.abs(fft)

    # =========================
    # SMOOTHING
    # =========================
    if config.stft_freq_smooth > 0 or config.stft_time_smooth > 0:
        spec = gaussian_filter(
            spec,
            sigma=(
                config.stft_freq_smooth * 2,
                config.stft_time_smooth * 2
            )
        )

    # =========================
    # EVENT WEIGHTING
    # =========================
    if event_idx is not None:
        dist = np.abs(np.arange(n) - event_idx)
        sigma = win_samples * 6
        weight = np.exp(-(dist**2) / (2 * sigma**2))
        spec *= (0.3 + weight)

    # =========================
    # NORMALIZATION
    # =========================
    # spec /= (np.percentile(spec, 99) + 1e-8)

    return freqs, spec

def step_spectrogram(cube, dt, config, key_prefix="stft"):

    st.subheader("🧠 Spectrogram Panel")

    # ======================================
    # LAYOUT
    # ======================================
    col1, col2 = st.columns([1, 2])

    # ======================================
    # LEFT PANEL (CONTROL)
    # ======================================
    with col1:

        st.markdown("### 📍 Event Selection")

        header = st.session_state.get("seismic_header")
        n_il, n_xl, n_t = cube.shape

        # Inline
        inlines = np.asarray(header["inlines"]) if header and "inlines" in header else np.arange(n_il)

        # Crossline
        xlines = np.asarray(header["crosslines"]) if header and "crosslines" in header else np.arange(n_xl)

        # Time
        times = np.asarray(header["times"]) if header and "times" in header else np.arange(n_t) * dt * 1000

        # INLINE
        il_val = st.select_slider(
            "Inline",
            options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key=f"{key_prefix}_inline"
        )
        il_idx = int(np.argmin(np.abs(inlines - il_val)))

        # CROSSLINE
        xl_val = st.select_slider(
            "Crossline",
            options=xlines.tolist(),
            value=xlines[len(xlines)//2],
            key=f"{key_prefix}_xline"
        )
        xl_idx = int(np.argmin(np.abs(xlines - xl_val)))

        # TIME
        t_val = st.select_slider(
            "Time (ms)",
            options=times.tolist(),
            value=times[len(times)//2],
            key=f"{key_prefix}_time"
        )
        t_idx = int(np.argmin(np.abs(times - t_val)))

        # SAVE EVENT
        st.session_state["stft_event"] = (il_idx, xl_idx, t_idx)
        st.success(f"📍 IL={il_val} | XL={xl_val} | T={t_val:.2f} ms")

        st.markdown("---")

        st.markdown("### ⚙️ Spectrogram Parameters")

        config.stft_window_ms = st.slider(
            "Window size (ms)",
            3.0, 50.0,
            float(getattr(config, "stft_window_ms", 9.0)),
            step=1.0,
            key=f"{key_prefix}_window_ms"
        )

        config.stft_freq_smooth = st.slider(
            "Frequency smoothing",
            0.0, 2.0,
            getattr(config, "stft_freq_smooth", 0.5),
            key=f"{key_prefix}_freq_smooth"
        )

        config.stft_time_smooth = st.slider(
            "Time smoothing",
            0.0, 2.0,
            getattr(config, "stft_time_smooth", 0.5),
            key=f"{key_prefix}_time_smooth"
        )

    # ======================================
    # RIGHT PANEL (COMPUTE + DISPLAY)
    # ======================================
    with col2:

        il, xl, t = st.session_state["stft_event"]
        trace = cube[il, xl, :]

        if header is not None and "sample_interval_ms" in header:
            dt_used = header["sample_interval_ms"] / 1000.0
        else:
            dt_used = dt

        # =========================
        # STFT
        # =========================
        freqs, spec_full = compute_full_spectrogram(
            trace,
            dt_used,
            config,
            event_idx=t
        )

        st.session_state["stft_freqs"] = freqs
        st.session_state["stft_spec"] = spec_full

        # ======================================
        # 🔥 2D SEISMIC VIEW + EVENT MARKER
        # ======================================
        st.markdown("### 📡 Seismic Section")

        show_seismic(
            cube,
            il,
            xl,
            t,
            header
        )
        st.markdown("---")
        show_trace_spectrogram(spec_full, freqs, dt_used)



