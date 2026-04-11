import streamlit as st
import numpy as np
from utils.render_cards import render_cards

def spectral_display():

    # =============================
    # center metric style
    # =============================
    st.markdown("""
    <style>
    div[data-testid="stMetric"] {
        text-align: center;
    }
    div[data-testid="stMetricLabel"],
    div[data-testid="stMetricValue"],
    div[data-testid="stMetricDelta"] {
        justify-content: center;
    }
    </style>
    """, unsafe_allow_html=True)

    result = st.session_state.get("spectral_result")
    if result is None:
        st.info("Run spectral decomposition first")
        return

    spec_cube = result.get("cube")
    freqs = result.get("freqs")
    header = st.session_state.get("seismic_header")

    if spec_cube is None or freqs is None:
        st.warning("Spectral output incomplete")
        return

    freqs = np.asarray(freqs)
    shape = spec_cube.shape
    ndim = spec_cube.ndim

    # =============================
    # 🔹 CUBE INFO
    # =============================
    st.markdown("### Spectral Cube Info")

    cube_metrics = {
        "Dimensions": str(shape),
        "Freq slices": len(freqs),
        "Freq range": f"{freqs.min():.1f} - {freqs.max():.1f} Hz"
    }

    render_cards(cube_metrics, cols_per_row=3)

    # =============================
    # 🔹 GEOMETRY
    # =============================
    st.markdown("### Geometry")

    if ndim == 4:
        n_il, n_xl, n_t, n_f = shape
        is_2d = (n_il == 1) or (n_xl == 1)

        if is_2d:
            n_trace = max(n_il, n_xl)

            geo_metrics = {
                "Type": "2D Line",
                "Trace": n_trace,
                "Samples": n_t
            }
            render_cards(geo_metrics, cols_per_row=3)

        else:
            geo_metrics = {
                "Type": "3D Volume",
                "Inline": n_il,
                "Crossline": n_xl,
                "Samples": n_t
            }
            render_cards(geo_metrics, cols_per_row=4)

    elif ndim == 3:
        n_trace, n_f, n_t = shape

        geo_metrics = {
            "Type": "2D Line",
            "Trace": n_trace,
            "Samples": n_t
        }
        render_cards(geo_metrics, cols_per_row=3)

    else:
        st.warning(f"Unexpected cube dimension: {shape}")

    # =============================
    # 🔹 HEADER INFO
    # =============================
    if header:
        st.markdown("### Seismic Sampling")

        dt = header.get("sample_interval_ms", "?")
        nyq = round(1000 / (2 * header.get("sample_interval_ms", 1)), 1)

        sampling_metrics = {
            "dt (ms)": dt,
            "Nyquist (Hz)": nyq
        }

        render_cards(sampling_metrics, cols_per_row=2)

    # =============================
    # 🔹 EXTRA INFO
    # =============================
    st.markdown("### Additional Info")

    extra_metrics = {
        "Total Frequencies": len(freqs),
        "Cube Shape": str(shape)
    }

    if len(freqs) > 1:
        df = np.mean(np.diff(freqs))
        extra_metrics["Freq Sampling"] = f"{df:.2f} Hz"

    render_cards(extra_metrics, cols_per_row=3)

    # =============================
    # interpretation hint
    # =============================
    with st.expander("Interpretation hints"):
        st.markdown(
            "🔴 low frequency → thick beds  \n"
            "🔵 high frequency → thin beds  \n\n"
            "**Low frequency dominance** → thick beds, large-scale structure  \n"
            "**High frequency dominance** → thin beds, stratigraphic detail  \n"
            "**RGB blend patterns** → lithology variation, channel detection, tuning thickness"
        )