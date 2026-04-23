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

    # =========================================================
    # DETECT MODE AUTOMATICALLY
    # =========================================================
    is_stft = hasattr(spec, "get_freq")

    # =========================================================
    # AXIS
    # =========================================================
    if is_stft:
        inlines = np.asarray(spec.inline)
        xlines  = np.asarray(spec.crossline)
        times   = np.asarray(spec.time)
        freqs   = np.asarray(spec.freqs)
        spec_cube = None
    else:
        inlines = np.asarray(header["inlines"])
        xlines  = np.asarray(header["crosslines"])
        times   = np.asarray(header["times"])
        freqs   = np.asarray(freqs)
        spec_cube = spec.data if hasattr(spec, "data") else spec

    # =========================================================
    # FREQUENCY VALIDATION
    # =========================================================
    if freqs is None or len(freqs) < 3:
        st.warning("Not enough frequency slices for RGB blend")
        return

    # =========================================================
    # 🔥 MODE-SPECIFIC UI (INI INTI FIX)
    # =========================================================

    if is_stft:
        # =========================
        # STFT → SELECTBOX (FIX YOUR REQUEST)
        # =========================
        col1, col2, col3 = st.columns(3)

        with col1:
            f_r = st.selectbox("🔴 Red", freqs, key=f"{key_prefix}_r")

        with col2:
            f_g = st.selectbox("🟢 Green", freqs, key=f"{key_prefix}_g")

        with col3:
            f_b = st.selectbox("🔵 Blue", freqs, key=f"{key_prefix}_b")

    else:
        # =========================
        # QUICK → MULTISELECT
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

    # =========================================================
    # EXTRACTION
    # =========================================================
    def extract(f):
        if is_stft:
            return np.squeeze(np.abs(spec.get_freq(f)))
        return np.squeeze(np.abs(select_frequency_slice(spec_cube, freqs, f)))

    cube_r = extract(f_r)
    cube_g = extract(f_g)
    cube_b = extract(f_b)

    cube_r, cube_g, cube_b = normalize_global_3d(cube_r, cube_g, cube_b)

    rgb_vol = np.stack([cube_r, cube_g, cube_b], axis=-1)

    rgb_r = rgb_vol[..., 0]
    rgb_g = rgb_vol[..., 1]
    rgb_b = rgb_vol[..., 2]
    rgb_scalar = 0.299 * rgb_r + 0.587 * rgb_g + 0.114 * rgb_b

    # =========================================================
    # SESSION STATE
    # =========================================================
    st.session_state["rgb_cube"] = rgb_vol
    st.session_state["rgb_r"] = rgb_r
    st.session_state["rgb_g"] = rgb_g
    st.session_state["rgb_b"] = rgb_b
    st.session_state["rgb_scalar"] = rgb_scalar
    st.session_state["rgb_header"] = {
        "inlines": inlines,
        "crosslines": xlines,
        "times": times
    }
    st.session_state["rgb_freqs_selected"] = (f_r, f_g, f_b)

    # =========================================================
    # VIEW
    # =========================================================
    view_header = {
        "inlines": inlines,
        "crosslines": xlines,
        "times": times
    }

    interactive_2d_viewer_rgb(
        rgb_vol,
        header=view_header,
        key_prefix=f"{key_prefix}_rgb"
    )

    # =========================================================
    # INFO
    # =========================================================
    mode_text = "STFT Guided" if is_stft else "Quick Compute"

    st.success(f"🎨 RGB ({mode_text}) ready")
    st.caption(f"R:{f_r:.1f} | G:{f_g:.1f} | B:{f_b:.1f}")

    # =========================================================
    # CHANNEL VIEW
    # =========================================================
    with st.expander("Individual RGB channels"):
        interactive_single_channel_rgb(cube_r, color="red", header=view_header, key_prefix=f"{key_prefix}_r")
        interactive_single_channel_rgb(cube_g, color="green", header=view_header, key_prefix=f"{key_prefix}_g")
        interactive_single_channel_rgb(cube_b, color="blue", header=view_header, key_prefix=f"{key_prefix}_b")
