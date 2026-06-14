def render_3d_rgb():

    import numpy as np
    import streamlit as st
    from ..visualization.viewer import interactive_3d_rgb

    mode_rgb = st.radio(
        "RGB Mode",
        ["Quick Compute", "Guided STFT"],
        horizontal=True,
        key="rgb3d_mode"
    )

    # =====================================================
    # MODE 1: QUICK
    # =====================================================
    if mode_rgb == "Quick Compute":

        result = st.session_state.get("rgb_quick")

        if result is None:
            st.warning("No RGB Quick data found. Generate RGB first.")
            return

        rgb_cube = result["cube"]
        header = result.get("header") or st.session_state.get("seismic_header")

        if rgb_cube is None:
            st.warning("RGB cube is empty")
            return

        interactive_3d_rgb(
            rgb_cube,
            header=header,
            key_prefix="rgb3d_main"
        )

    # =====================================================
    # MODE 2: STFT
    # =====================================================
    else:

        result = st.session_state.get("rgb_stft")

        if result is None:
            st.warning("No STFT RGB found")
            return

        cube = result["cube"]
        header = result["header"]   # 🔥 FIX INI (WAJIB)

        # =================================================
        # OPTIONAL: rebuild RGB (kalau belum final cube)
        # =================================================
        r, g, b = result["r"], result["g"], result["b"]

        rgb_cube = np.stack([r, g, b], axis=-1)

        st.session_state["rgb_stft_cube_3d"] = rgb_cube

        interactive_3d_rgb(
            rgb_cube,
            header=header,
            key_prefix="rgb3d_stft"
        )