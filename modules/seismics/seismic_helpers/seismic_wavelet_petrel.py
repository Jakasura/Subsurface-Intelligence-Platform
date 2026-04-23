import numpy as np
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from io import BytesIO


KEY = "petrel"


# =========================================================
# CORE
# =========================================================

def extract_wavelet_petrel(
    cube,
    inline_range,
    xline_range,
    time_range,
    method,
    normalize,
    zero_phase,
    taper,
    phase_rotation,
    length
):

    subcube = cube[
        inline_range[0]:inline_range[1],
        xline_range[0]:xline_range[1],
        time_range[0]:time_range[1]
    ]

    traces = subcube.reshape(-1, subcube.shape[-1])


    if method == "Statistical":
        wavelet = np.mean(traces, axis=0)
    elif method == "Stack":
        # default stack: sum
        wavelet = np.sum(traces, axis=0)
    elif method == "RMS":
        wavelet = np.sqrt(np.mean(traces**2, axis=0))
    elif method == "Median":
        wavelet = np.median(traces, axis=0)


    # taper
    if taper:

        wavelet *= np.hanning(len(wavelet))


    # zero phase
    if zero_phase:

        peak = np.argmax(np.abs(wavelet))

        shift = len(wavelet)//2 - peak

        wavelet = np.roll(wavelet, shift)


    # phase rotation
    if phase_rotation != 0:

        phase = np.deg2rad(phase_rotation)

        analytic = np.fft.ifft(

            np.fft.fft(wavelet)
            *
            np.exp(1j*phase)

        )

        wavelet = np.real(analytic)


    # trim length
    if length < len(wavelet):

        center = len(wavelet)//2

        start = center - length//2

        end = start + length

        wavelet = wavelet[start:end]



    # normalize
    if normalize:

        maxamp = np.max(np.abs(wavelet))

        if maxamp != 0:

            wavelet /= maxamp


    return wavelet


# =========================================================
# SPECTRUM
# =========================================================

def compute_spectrum(wavelet, dt):

    freq = np.fft.rfftfreq(len(wavelet), dt)

    fft = np.fft.rfft(wavelet)

    amp = np.abs(fft)

    phase = np.angle(fft)

    return freq, amp, phase


# =========================================================
# QC
# =========================================================

def compute_qc(freq, amp):

    dom = freq[np.argmax(amp)]

    bw = freq[amp > 0.5*np.max(amp)]

    bandwidth = bw.max() - bw.min()

    peak = np.max(amp)

    return dom, bandwidth, peak


# =========================================================
# PLOT
# =========================================================

def plot_all(t, wavelet, dt):

    freq, amp, phase = compute_spectrum(wavelet, dt)

    dom, bw, peak = compute_qc(freq, amp)


    st.info(f"""
Dominant Frequency : {dom:.2f} Hz  
Bandwidth : {bw:.2f} Hz  
Peak Amplitude : {peak:.2f}
""")


    fig = go.Figure()

    fig.add_trace(go.Scatter(x=t,y=wavelet))

    fig.update_layout(title="Wavelet")

    st.plotly_chart(fig,use_container_width=True,key=f"{KEY}_plot1")



    fig2 = go.Figure()

    fig2.add_trace(go.Scatter(x=freq,y=amp))

    fig2.update_layout(title="Amplitude Spectrum")

    st.plotly_chart(fig2,use_container_width=True,key=f"{KEY}_plot2")



    fig3 = go.Figure()

    fig3.add_trace(go.Scatter(x=freq,y=phase))

    fig3.update_layout(title="Phase Spectrum")

    st.plotly_chart(fig3,use_container_width=True,key=f"{KEY}_plot3")


# =========================================================
# EXPORT
# =========================================================
def export_all(t, wavelet):

    min_len = min(len(t), len(wavelet))

    t = t[:min_len]

    wavelet = wavelet[:min_len]

    df = pd.DataFrame({

        "time": t,

        "amplitude": wavelet

    })



    buffer = BytesIO()

    df.to_csv(buffer,index=False)

    buffer.seek(0)


    st.download_button(

        "Export CSV",
        buffer,
        "wavelet.csv",
        key=f"{KEY}_csv"

    )


    txt = ""

    for ti,wi in zip(t,wavelet):

        txt += f"{ti} {wi}\n"


    st.download_button(

        "Export Petrel ASCII",
        txt,
        "wavelet.asc",
        key=f"{KEY}_asc"

    )


# =========================================================
# TAB
# =========================================================
def render_wavelet_tab_petrel(

    cube,
    dt,
    inline_numbers,
    crossline_numbers

):

    st.subheader("Petrel Style Wavelet Extraction")

    if cube is None:

        st.warning("No seismic cube loaded")
        return


    # ==========================================
    # DETECT MODE
    # ==========================================
    dim = cube.ndim

    # REAL 3D
    if dim == 3 and cube.shape[0] > 1 and cube.shape[1] > 1:

        mode = "3D"

        n_il, n_xl, n_t = cube.shape

        inline_numbers = np.asarray(inline_numbers)
        crossline_numbers = np.asarray(crossline_numbers)

        cube_view = cube


    # REAL 2D
    elif dim == 2 or (dim == 3 and (cube.shape[0] == 1 or cube.shape[1] == 1)):

        mode = "2D"

        if dim == 3:
            cube = cube.squeeze()

        n_tr, n_t = cube.shape

        inline_numbers = np.arange(n_tr)

        cube_view = cube[:, np.newaxis, :]

        n_il, n_xl, n_t = cube_view.shape

    else:

        st.error("Invalid cube dimension")
        return




    # ==========================================
    # INLINE / TRACE SLIDER
    # ==========================================

    if mode == "3D":

        il_min, il_max = st.select_slider(

            "Inline Range",

            options=inline_numbers,

            value=(inline_numbers[0], inline_numbers[-1]),

            key="petrel_inline_range"

        )


        il0 = int(np.where(inline_numbers == il_min)[0][0])

        il1 = int(np.where(inline_numbers == il_max)[0][0]) + 1


    else:
        il0 = 0

        il1 = n_tr


    # ==========================================
    # CROSSLINE SLIDER (ONLY 3D)
    # ==========================================
    if mode == "3D" and len(crossline_numbers) > 1:

        xl_min, xl_max = st.select_slider(
            "Crossline Range",
            options=crossline_numbers,
            value=(crossline_numbers[0], crossline_numbers[-1]),
            key="petrel_xline_range"
        )

        xl0 = int(np.where(crossline_numbers == xl_min)[0][0])
        xl1 = int(np.where(crossline_numbers == xl_max)[0][0]) + 1

    else:

        xl0 = 0
        xl1 = 1

    # ==========================================
    # TIME RANGE
    # ==========================================

    if mode == "3D":

        t_min, t_max = st.slider(

            "Time Range (samples)",

            0,

            n_t - 1,

            (0, n_t - 1),

            key="petrel_time_range"

        )

        t0 = t_min

        t1 = t_max + 1

    else:

        # 2D → gunakan semua time

        t0 = 0

        t1 = n_t


    # ==========================================
    # OPTIONS
    # ==========================================

    method = st.selectbox(

        "Method",
        ["Median", "RMS", "Stack", "Statistical"],
        key=f"{KEY}_method"
    )
    normalize = st.checkbox(
        "Normalize",
        True,
        key=f"{KEY}_norm"
    )
    zero_phase = st.checkbox(

        "Zero Phase",

        True,

        key=f"{KEY}_zero"
    )

    taper = st.checkbox(
        "Taper",
        True,
        key=f"{KEY}_taper"
    )

    phase_rotation = st.slider(
        "Phase Rotation",
        -180,
        180,
        0,
        key=f"{KEY}_phase"
    )

    length = st.slider(
        "Length",
        32,
        n_t,
        min(128, n_t),
        key=f"{KEY}_length"
    )

    # ==========================================
    # DEBUG
    # ==========================================
    # ==========================================
    # DEBUG INFO
    # ==========================================
    with st.expander("Information"):

        if mode == "3D":

            st.write("Inline index:", il0, il1)
            st.write("Crossline index:", xl0, xl1)
            st.write("Time index:", t0, t1)

            st.write("Shape:", cube.shape)
            st.write("Dimension: 3D seismic")


        elif mode == "2D":

            st.write("Trace index:", il0, il1)
            st.write("Time index:", t0, t1)

            st.write("Shape:", cube.shape)
            st.write("Dimension: 2D seismic")

    # ==========================================
    # EXTRACT
    # ==========================================
    if st.button(
        "Extract Wavelet",
        key=f"{KEY}_extract"
    ):

        wavelet = extract_wavelet_petrel(
            cube_view,
            (il0, il1),
            (xl0, xl1),
            (t0, t1),
            method,
            normalize,
            zero_phase,
            taper,
            phase_rotation,
            length
        )

        t = np.arange(len(wavelet)) * dt
        st.session_state[f"{KEY}_wavelet"] = wavelet
        st.session_state[f"{KEY}_time"] = t

    # ==========================================
    # DISPLAY
    # ==========================================

    if f"{KEY}_wavelet" in st.session_state:


        plot_all(

            st.session_state[f"{KEY}_time"],

            st.session_state[f"{KEY}_wavelet"],

            dt

        )


        export_all(

            st.session_state[f"{KEY}_time"],

            st.session_state[f"{KEY}_wavelet"]

        )
