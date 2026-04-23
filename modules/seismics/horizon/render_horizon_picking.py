import streamlit as st
import numpy as np
import plotly.graph_objects as go
from .horizon_helpers import save_manual_pick, auto_pick_horizon, propagate_horizon, auto_track_horizon, manual_track_horizon
from streamlit_plotly_events import plotly_events


import streamlit as st
import numpy as np
import plotly.graph_objects as go
from streamlit_plotly_events import plotly_events

from .core.horizon_state import init_state, add_seed, set_surface
from .engine.tracking import auto_track_horizon
from .engine.propagation import propagate_with_dip


def render_horizon_picking():
    st.subheader("Horizon Picking")
    cube = st.session_state.get("seismic_cube")
    if st.session_state.get("seismic_cube") is None:

        st.info("📂 Please load seismic cube first to use Horizon Picking")

        st.markdown("""
        ## 🧭 Horizon Interpretation Module

        This module becomes active after loading seismic data.

        ---

        ### 📌 Available Features

        • ✋ Manual Horizon Picking (inline / xline based selection)  
        • 🤖 Auto Horizon Detection (amplitude / threshold based)  
        • 📍 Point-based horizon constraints  
        • 🧩 Horizon storage in session memory  
        • 📈 Horizon profile visualization  
        • 🧭 Horizon tracking (seed-based extension - coming soon)  
        • 🧊 Integration with Geobody Extraction  

        ---

        ### 🔗 Downstream Integration

        Once horizons are defined, they can be used for:

        • Geobody Extraction Constraints  
        • Time/Depth Window Filtering  
        • Structural Interpretation  
        • Reservoir Boundary Definition  
        • 3D Surface Reconstruction  

        ---

        ### 🚀 Workflow Position

        Upload → View → Attribute → **Horizon Picking** → Geobody Extraction
        """)

        return

    init_state()

    if "last_pick" not in st.session_state:
        st.session_state.last_pick = None

    header = st.session_state.get("seismic_header", {})
    inlines = np.array(header.get("inlines", np.arange(cube.shape[0])))
    xlines = np.array(header.get("crosslines", np.arange(cube.shape[1])))

    # =========================
    # MODE + VIEW
    # =========================
    mode = st.radio("Mode", ["Auto Tracking", "Manual Seed"], key="horizon_mode")
    view = st.radio("View", ["Inline", "Crossline"], key="horizon_view")

    inline_val = st.selectbox("Inline", inlines, key="horizon_inline_select")
    xline_val = st.selectbox("Xline", xlines, key="horizon_xline_select")

    il = np.where(inlines == inline_val)[0][0]
    xl = np.where(xlines == xline_val)[0][0]

    # =========================
    # SLICE
    # =========================
    if view == "Inline":
        slice_2d = cube[il, :, :].T
        title = f"Inline {inline_val}"
    else:
        slice_2d = cube[:, xl, :].T
        title = f"Xline {xline_val}"

    norm = (slice_2d - slice_2d.min()) / (slice_2d.max() + 1e-6)

    fig = go.Figure(go.Heatmap(z=norm, colorscale="RdBu", zmid=0))

    fig.update_layout(
        title=title,
        height=650,
        clickmode="event"   # 🔥 IMPORTANT FIX
    )

    # =========================
    # EVENT CAPTURE
    # =========================
    click = plotly_events(
        fig,
        click_event=True,
        key="horizon_picker_event"   # 🔥 FIXED
    )

    # =========================
    # PROCESS
    # =========================
    if click:
        event = click[0]

        # 🔥 anti ghost click
        if st.session_state.last_pick == event:
            return

        st.session_state.last_pick = event

        x = event["x"]
        t = event["y"]

        if view == "Inline":
            add_seed(il, x, t)

            if mode == "Auto Tracking":
                horizon = auto_track_horizon(cube, il, x, t)
            else:
                horizon = propagate_with_dip(cube, il, x, t)

        else:
            add_seed(xl, x, t)

            horizon = propagate_with_dip(cube, xl, x, t)

        set_surface(horizon)
        st.rerun()

    # =========================
    # DISPLAY HORIZON
    # =========================
    if st.session_state.horizon_surface is not None:
        horizon = st.session_state.horizon_surface

        idx = il if view == "Inline" else xl
        h = horizon[idx]

        fig.add_trace(
            go.Scatter(
                x=np.arange(len(h)),
                y=h,
                mode="lines",
                line=dict(color="yellow", width=2)
            )
        )

    st.plotly_chart(fig, use_container_width=True)