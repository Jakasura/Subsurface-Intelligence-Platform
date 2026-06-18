import streamlit as st
from ..spectral.visualization.viewer import (
    interactive_2d_viewer_rgb,
    interactive_single_channel_rgb,
    interactive_3d_rgb
)
from .select_volume_ui import select_volume_ui
from .create_rgb_cube import create_rgb_cube

STATE_KEY = "rgb_attr_blend"


def _init_state():
    if STATE_KEY not in st.session_state:
        st.session_state[STATE_KEY] = {
            "cube": None,
            "channels": {"r": None, "g": None, "b": None},
            "meta": {
                "r_name": None, "g_name": None, "b_name": None,
                "r_source": None, "g_source": None, "b_source": None,
                "shape": None
            }
        }


def render_rgb_blend_tab():

    # ==============================
    # CHECK SEISMIC CUBE
    # ==============================
    st.subheader("🎨 RGB Blend Viewer")
    cube = st.session_state.get("seismic_cube")

    if cube is None:

        st.info(
            "📂 Please load seismic cube first to use RGB Blend"
        )

        st.markdown("""
        ### Available after loading seismic cube:

        • RGB Attribute Blending  
        • Multi-volume Color Fusion  
        • Spectral Visualization  
        • Channel Combination (R / G / B)  
        • 2D RGB Slice Viewer  
        • 3D RGB Volume Viewer  

        ---
        """)

        return


    _init_state()

    # ==============================
    # CHANNEL SELECTOR
    # ==============================
    c1, c2, c3 = st.columns(3)

    with c1:
        r_meta = select_volume_ui("Red", "rgb_attr_r")
    with c2:
        g_meta = select_volume_ui("Green", "rgb_attr_g")
    with c3:
        b_meta = select_volume_ui("Blue", "rgb_attr_b")

    # ==============================
    # GENERATE RGB
    # ==============================
    if st.button("Generate RGB Volume", type="primary"):

        if not all([r_meta, g_meta, b_meta]):
            st.warning("Select all channels first")
            return

        try:
            with st.spinner("Computing RGB Cube..."):
                rgb_cube = create_rgb_cube(
                    r_meta["data"],
                    g_meta["data"],
                    b_meta["data"]
                )

                state = st.session_state[STATE_KEY]

                state["cube"] = rgb_cube
                state["channels"] = {
                    "r": rgb_cube[..., 0],
                    "g": rgb_cube[..., 1],
                    "b": rgb_cube[..., 2]
                }

                state["meta"] = {
                    "r_name": r_meta["name"],
                    "g_name": g_meta["name"],
                    "b_name": b_meta["name"],
                    "r_source": r_meta["source"],
                    "g_source": g_meta["source"],
                    "b_source": b_meta["source"],
                    "shape": rgb_cube.shape
                }

            st.success("RGB Cube Generated Successfully")
            st.toast("RGB Cube Generated Successfully 🚀")

        except Exception as e:
            st.error(str(e))
            return

    # ==============================
    # LOAD FROM STATE
    # ==============================
    state = st.session_state[STATE_KEY]
    rgb_cube = state["cube"]

    if rgb_cube is None:
        st.info("Generate RGB cube first")
        return

    r_cube = state["channels"]["r"]
    g_cube = state["channels"]["g"]
    b_cube = state["channels"]["b"]

    header = st.session_state.get("seismic_header", {})

    # ==============================
    # VIEWER TABS
    # ==============================
    tab2d, tab3d = st.tabs(["2D Viewer", "3D Viewer"])

    # ==============================
    # 2D VIEW
    # ==============================
    with tab2d:

        st.markdown("### Individual channels")

        c1, c2, c3 = st.columns(3)

        with c1:
            interactive_single_channel_rgb(
                r_cube,
                color="red",
                header=header,
                key_prefix="rgb_attr_2d_r"
            )

        with c2:
            interactive_single_channel_rgb(
                g_cube,
                color="green",
                header=header,
                key_prefix="rgb_attr_2d_g"
            )

        with c3:
            interactive_single_channel_rgb(
                b_cube,
                color="blue",
                header=header,
                key_prefix="rgb_attr_2d_b"
            )

        st.markdown("### RGB blend")

        interactive_2d_viewer_rgb(
            rgb_cube,
            header=header,
            key_prefix="rgb_attr_2d"
        )

    # ==============================
    # 3D VIEW
    # ==============================
    with tab3d:
        interactive_3d_rgb(
            rgb_cube,
            header=header,
            key_prefix="rgb_attr_3d"
        )

    # ==============================
    # DEBUG
    # ==============================
    with st.expander("RGB metadata"):
        st.json(state["meta"])