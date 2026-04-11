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
# main (FIXED + STATE CONNECTED)
# =========================================================
def show_freq_slice(spec=None, freqs=None, header=None, key_prefix="spec_slice"):
    """
    Supports:
    - SpectralVolume object
    - raw cube
    - Streamlit session_state fallback (IMPORTANT FIX)
    """

    import streamlit as st
    import numpy as np

    # =========================================================
    # 🔥 AUTO LOAD FROM SESSION STATE (MAIN FIX)
    # =========================================================
    if spec is None:
        spec = st.session_state.get("spectral", None)

    if freqs is None:
        freqs = st.session_state.get("spectral_freqs", None)

    if spec is None:
        st.warning("No spectral data in session_state. Run spectral first.")
        return

    # =========================================================
    # UNIFIED INPUT HANDLING
    # =========================================================
    if hasattr(spec, "data") and hasattr(spec, "freqs"):
        spec_cube = spec.data
        freqs = spec.freqs if freqs is None else freqs
        is_object = True
    else:
        spec_cube = spec
        is_object = False

    if freqs is None or len(freqs) == 0:
        st.warning("No frequencies available")
        return

    header = header or {}
    freqs_np = np.asarray(freqs)

    # =========================================================
    # VIEW MODE
    # =========================================================
    view_mode = st.radio(
        "View Mode",
        ["Frequency Slice", "Spectral Panel"],
        horizontal=True,
        key=f"{key_prefix}_view_mode"
    )

    # =========================================================
    # AXIS
    # =========================================================
    inlines = np.asarray(header.get("inlines", np.arange(spec_cube.shape[0])))
    xlines  = np.asarray(header.get("crosslines", np.arange(spec_cube.shape[1])))

    n_t = spec_cube.shape[2]
    dt = header.get("sample_interval_ms", 1)

    times = np.asarray(
        header.get(
            "times",
            header.get(
                "time",
                np.arange(n_t) * dt
            )
        )
    )
    # =========================================================
    # FREQUENCY SLICE
    # =========================================================
    if view_mode == "Frequency Slice":

        f = st.slider(
            "Frequency (Hz)",
            float(freqs_np.min()),
            float(freqs_np.max()),
            float(freqs_np[len(freqs_np)//2]),
            key=f"{key_prefix}_freq"
        )

        if is_object:
            cube_f = spec.get_freq_by_value(f)
        else:
            cube_f = select_frequency_slice(spec_cube, freqs_np, f)

        cube_f = np.squeeze(cube_f)

        if cube_f.ndim == 3:

            n_il, n_xl, n_t = cube_f.shape

            slice_type = st.radio(
                "Slice Type",
                ["Inline", "Crossline", "Time Slice"],
                index=2,
                horizontal=True,
                key=f"{key_prefix}_slice_type"
            )

            if slice_type == "Inline":

                il = st.select_slider(
                    "Inline",
                    options=inlines.tolist(),
                    value=inlines[len(inlines)//2],
                    key=f"{key_prefix}_inline"
                )

                il_idx = np.where(inlines == il)[0][0]

                data = cube_f[il_idx, :, :]
                x_vals = xlines
                y_vals = times   # ✅ FIX

                x_label = "Crossline"
                y_label = "Time (ms)"


            elif slice_type == "Crossline":

                xl = st.select_slider(
                    "Crossline",
                    options=xlines.tolist(),
                    value=xlines[len(xlines)//2],
                    key=f"{key_prefix}_crossline"
                )

                xl_idx = np.where(xlines == xl)[0][0]

                data = cube_f[:, xl_idx, :]
                x_vals = inlines
                y_vals = times   # ✅ FIX

                x_label = "Inline"
                y_label = "Time (ms)"

            else:
                t_val = st.slider(
                    "Time (ms)",
                    float(times.min()),
                    float(times.max()),
                    float(times[len(times)//2]),
                    key=f"{key_prefix}_time"
                )

                t_idx = int(np.argmin(np.abs(times - t_val)))

                data = cube_f[:, :, t_idx]
                x_vals = inlines
                y_vals = xlines

                x_label = "Inline"
                y_label = "Crossline"

            interactive_2d_viewer(
                data,
                header={
                    "x_axis": x_vals,
                    "y_axis": y_vals,
                    "x_label": x_label,
                    "y_label": y_label
                },
                key_prefix=f"{key_prefix}_slice_view"
            )

        else:
            interactive_2d_viewer(cube_f, key_prefix=f"{key_prefix}_2d")

    # =========================================================
    # SPECTRAL PANEL
    # =========================================================
    else:

        if spec_cube.ndim == 4:
            show_spectrogram_panel(
                spec_cube=spec_cube,
                freqs=freqs_np,
                header=header,
                key_prefix=f"{key_prefix}_panel"
            )
        else:
            st.warning("Spectral panel requires 4D cube (IL, XL, Time, Freq)")