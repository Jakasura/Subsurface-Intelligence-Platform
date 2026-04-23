import streamlit as st
import numpy as np

from ..spectral_utils import select_frequency_slice
from .viewer import interactive_2d_viewer, show_spectrogram_panel


# =========================================================
# helpers (KEEP)
# =========================================================
def ensure_list(arr):
    if arr is None:
        return []
    return arr.tolist() if hasattr(arr, "tolist") else list(arr)


def get_mid_value(arr):
    return None if len(arr) == 0 else arr[len(arr)//2]


def find_index(axis, value):
    axis_np = np.asarray(axis)
    return int(np.argmin(np.abs(axis_np - value)))


# =========================================================
# main (FIXED + STATE CONNECTED + SAFE)
# =========================================================
def show_freq_slice(spec=None, freqs=None, header=None, key_prefix="spec_slice"):
    st.info("This feature only work for Quick Compute")

    if spec is None:
        spec = st.session_state.get("spectral", None)

    if freqs is None:
        freqs = st.session_state.get("spectral_freqs", None)

    if spec is None:
        st.warning("No spectral data in session_state. Run spectral using Quick Compute first.")
        return

    # =========================
    # UNIFIED INPUT
    # =========================
    if hasattr(spec, "data") and hasattr(spec, "freqs"):
        spec_cube = spec.data
        freqs = spec.freqs if freqs is None else freqs
    else:
        spec_cube = spec

    if freqs is None:
        st.warning("No frequencies available")
        return

    freqs_np = np.asarray(freqs)

    # =========================
    # 🔥 SAFE FIX (CRITICAL)
    # =========================
    if freqs_np.size == 0:
        st.warning("Empty frequency array")
        return

    fmin = float(np.min(freqs_np))
    fmax = float(np.max(freqs_np))

    # 🚨 FIX: prevent slider crash
    if fmin == fmax:
        fmax = fmin + 1e-3
        freqs_np = np.linspace(fmin, fmax, 10)

    # =========================
    # VIEW MODE
    # =========================
    view_mode = st.radio(
        "View Mode",
        ["Frequency Slice", "Spectral Panel"],
        horizontal=True,
        key=f"{key_prefix}_view_mode"
    )

    inlines = np.asarray(header.get("inlines", np.arange(spec_cube.shape[0])))
    xlines = np.asarray(header.get("crosslines", np.arange(spec_cube.shape[1])))

    n_t = spec_cube.shape[2]
    dt = header.get("sample_interval_ms", 1)

    times = np.asarray(header.get("times", np.arange(n_t) * dt))


    # =========================
    # FREQUENCY SLICE
    # =========================
    if view_mode == "Frequency Slice":

        mid = freqs_np[len(freqs_np)//2]

        f = st.slider(
            "Frequency (Hz)",
            float(fmin),
            float(fmax),
            float(mid),
            key=f"{key_prefix}_freq"
        )

        if hasattr(spec, "get_freq_by_value"):
            cube_f = spec.get_freq_by_value(f)
        else:
            cube_f = select_frequency_slice(spec_cube, freqs_np, f)

        cube_f = np.squeeze(cube_f)

        if cube_f.ndim == 3:

            slice_type = st.radio(
                "Slice Type",
                ["Inline", "Crossline", "Time Slice"],
                index=2,
                horizontal=True,
                key=f"{key_prefix}_slice_type"
            )

            if slice_type == "Inline":
                il = st.select_slider("Inline", inlines.tolist(), inlines[len(inlines)//2])
                idx = np.where(inlines == il)[0][0]

                data = cube_f[idx, :, :]
                x_vals, y_vals = xlines, times

            elif slice_type == "Crossline":
                xl = st.select_slider("Crossline", xlines.tolist(), xlines[len(xlines)//2])
                idx = np.where(xlines == xl)[0][0]

                data = cube_f[:, idx, :]
                x_vals, y_vals = inlines, times

            else:
                t_val = st.slider(
                    "Time (ms)",
                    float(times.min()),
                    float(times.max()),
                    float(times[len(times)//2])
                )
                t_idx = int(np.argmin(np.abs(times - t_val)))

                data = cube_f[:, :, t_idx]
                x_vals, y_vals = inlines, xlines

            interactive_2d_viewer(
                data,
                header={"x_axis": x_vals, "y_axis": y_vals},
                key_prefix=f"{key_prefix}_slice"
            )

        else:
            interactive_2d_viewer(cube_f, key_prefix=f"{key_prefix}_2d")


    # =========================
    # SPECTRAL PANEL
    # =========================
    elif view_mode == "Spectral Panel":

        if spec_cube.ndim == 4:
            show_spectrogram_panel(
                spec_cube=spec_cube,
                freqs=freqs_np,
                header=header,
                key_prefix=f"{key_prefix}_panel"
            )
        else:
            st.warning("Spectral panel requires 4D cube (IL, XL, Time, Freq)")