import numpy as np
import streamlit as st
from ..visualization.viewer import interactive_3d_spectral

def render_3d_spectral(result, interactive_3d_spectral):

    freqs_np = np.asarray(result["freqs"])

    if freqs_np.size < 2 or np.min(freqs_np) == np.max(freqs_np):
        st.warning("⚠️ Invalid frequency axis → using fallback")
        freqs_np = np.linspace(1, 50, result["cube"].shape[-1])

    f = st.slider(
        "Frequency (Hz)",
        float(freqs_np.min()),
        float(freqs_np.max()),
        float(freqs_np[len(freqs_np)//2]),
        key="spec3d_freq"
    )

    f_idx = int(np.argmin(np.abs(freqs_np - f)))

    cube_3d = result["cube"][..., f_idx]

    interactive_3d_spectral(
        cube_3d,
        header={
            "inlines": result["inlines"],
            "crosslines": result["crosslines"],
            "times": result["time"]
        },
        key_prefix="spec3d_main"
    )