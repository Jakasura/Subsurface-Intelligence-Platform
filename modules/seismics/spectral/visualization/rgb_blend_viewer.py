import numpy as np
import streamlit as st

from ..spectral_utils import select_frequency_slice
from .viewer import interactive_2d_viewer_rgb, interactive_single_channel_rgb


# =========================================================
# helpers
# =========================================================
def closest_freq(target, freqs):
    freqs = np.asarray(freqs)
    return float(freqs[np.argmin(np.abs(freqs - target))])


def normalize_global_3d(r, g, b):
    stack = np.stack([r, g, b])
    p = np.percentile(stack, 99)
    if p == 0:
        return r, g, b
    return r / p, g / p, b / p

# =========================================================
# MAIN
# =========================================================
def show_rgb_blend(spec, freqs=None, header=None, key_prefix="rgb_blend"):

    if hasattr(spec, "data") and hasattr(spec, "freqs"):
        spec_cube = spec.data

        inlines = np.asarray(spec.inline)
        xlines  = np.asarray(spec.crossline)
        times   = np.asarray(spec.time)

        freqs = np.asarray(spec.freqs)

    else:
        spec_cube = spec
        inlines = header["inlines"]
        xlines  = header["crosslines"]
        times   = header["times"]

    freqs = np.asarray(freqs)
    if freqs is None or len(freqs) < 3:
        st.warning("Not enough frequency slices for RGB blend")
        return

    # =========================
    # freq selection
    # =========================
    default_rgb = [
        closest_freq(10, freqs),
        closest_freq(25, freqs),
        closest_freq(45, freqs)
    ]

    rgb_freqs = st.multiselect(
        "RGB Blend Frequencies",
        options=freqs.tolist(),
        default=default_rgb,
        key=f"{key_prefix}_freqs"
    )

    if len(rgb_freqs) != 3:
        st.info("Select exactly 3 frequencies")
        return

    f_r, f_g, f_b = sorted(rgb_freqs)

    # =========================
    # extract slices
    # =========================
    def extract(f):
        if hasattr(spec, "get_freq_by_value"):
            return np.squeeze(np.abs(spec.get_freq_by_value(f)))
        return np.squeeze(np.abs(select_frequency_slice(spec_cube, freqs, f)))

    cube_r = extract(f_r)
    cube_g = extract(f_g)
    cube_b = extract(f_b)

    cube_r, cube_g, cube_b = normalize_global_3d(cube_r, cube_g, cube_b)

    # =========================
    # RGB volume (FINAL)
    # =========================
    rgb_vol = np.stack([cube_r, cube_g, cube_b], axis=-1)

    # =========================================================
    # SPLIT CHANNELS (🔥 WAJIB untuk geobody)
    # =========================================================
    rgb_r = rgb_vol[..., 0]
    rgb_g = rgb_vol[..., 1]
    rgb_b = rgb_vol[..., 2]

    # =========================================================
    # LUMINANCE (🔥 PALING PENTING)
    # =========================================================
    rgb_scalar = 0.299 * rgb_r + 0.587 * rgb_g + 0.114 * rgb_b

    # =========================================================
    # SAVE TO SESSION (🔥 IMPORTANT FIX)
    # =========================================================
    st.session_state["rgb_cube"] = rgb_vol

    # 🔥 tambahkan ini
    st.session_state["rgb_r"] = rgb_r
    st.session_state["rgb_g"] = rgb_g
    st.session_state["rgb_b"] = rgb_b
    st.session_state["rgb_scalar"] = rgb_scalar

    # optional alias (biar compatible)
    st.session_state["rgb_blend"] = rgb_vol

    st.session_state["rgb_header"] = {
        "inlines": inlines,
        "crosslines": xlines,
        "times": times
    }
    st.session_state["rgb_freqs_selected"] = (f_r, f_g, f_b)

    # =========================================================
    # SAFE GEOMETRY
    # =========================================================
    inlines = np.asarray(inlines)
    xlines = np.asarray(xlines)
    times = np.asarray(times)

    n_il, n_xl, n_t = rgb_vol.shape[:3]

    if len(inlines) != n_il:
        raise ValueError("Inline size mismatch")

    if len(xlines) != n_xl:
        raise ValueError("Crossline size mismatch")

    if len(times) != n_t:
        raise ValueError("Time size mismatch")

    view_header = {
        "inlines": inlines,
        "crosslines": xlines,
        "times": times
    }

    # =========================
    # 2D VIEW
    # =========================
    interactive_2d_viewer_rgb(
        rgb_vol,
        header=view_header,
        key_prefix=f"{key_prefix}_rgb"
    )

    # =========================================================
    # INFO (biar user tau ini kepake di 3D)
    # =========================================================
    st.success("🎨 RGB cube ready for 3D visualization")

    st.caption(
        f"Frequencies → R:{f_r:.1f} Hz | G:{f_g:.1f} Hz | B:{f_b:.1f} Hz"
    )

    # =========================================================
    # DEBUG
    # =========================================================
    with st.expander("DEBUG RGB volume"):
        st.write(
            f"rgb_vol: {rgb_vol.shape} | IL: {n_il} | XL: {n_xl} | T: {n_t}"
        )

    # =========================================================
    # CHANNEL VIEW
    # =========================================================
    with st.expander("Individual RGB channels"):
        interactive_single_channel_rgb(cube_r, color="red", header=header, key_prefix=f"{key_prefix}_r")
        interactive_single_channel_rgb(cube_g, color="green", header=header, key_prefix=f"{key_prefix}_g")
        interactive_single_channel_rgb(cube_b, color="blue", header=header, key_prefix=f"{key_prefix}_b")