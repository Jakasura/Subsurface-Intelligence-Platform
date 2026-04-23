import streamlit as st
import numpy as np
import plotly.graph_objects as go

from .avo_gather import extract_avo_gather
from .avo_analysis import compute_avo_curve
from .avo_attributes import compute_avo_attributes
from .avo_classification import classify_rutherford_williams
from .avo_crossplot import plot_avo_crossplot
from .avo_export import export_avo_csv, export_avo_volume


def render_avo_tab():

    st.subheader("AVO Analysis")

    # ==========================================
    # INIT SESSION
    # ==========================================
    if "seismic_cube" not in st.session_state:
        st.session_state["seismic_cube"] = None

    cube = st.session_state["seismic_cube"]

    # ==========================================
    # NO DATA
    # ==========================================
    if cube is None:

        st.info("📂 Please load seismic cube first to use AVO Analysis")

        st.markdown("""
        ##Available after loading seismic:

        • AVO Gather  
        • AVO Curve  
        • Intercept & Gradient  
        • AVO Classification  

        ---""")

        return

    # ==========================================
    # VALIDATION
    # ==========================================
    if cube.ndim != 3:
        st.error("Cube must be 3D numpy array")
        return

    n_il, n_xl, n_t = cube.shape

    # 🚨 BLOCK 2D
    if n_il == 1 or n_xl == 1:
        st.warning(
            "⚠️ AVO Analysis requires 3D seismic cube.\n\n"
            "Loaded data appears to be 2D seismic.\n\n"
            "Please load 3D seismic."
        )
        return

    # ==========================================
    # SLIDERS
    # ==========================================
    col1, col2 = st.columns(2)

    with col1:
        il_idx = st.slider(
            "Inline",
            0,
            n_il - 1,
            n_il // 2,
            key="avo_il"
        )

    with col2:
        xl_idx = st.slider(
            "Crossline",
            0,
            n_xl - 1,
            n_xl // 2,
            key="avo_xl"
        )

    offset_axis = 0 if st.radio(
        "Offset Direction",
        ["Crossline", "Inline"],
        horizontal=True
    ) == "Crossline" else 1

    angles = np.linspace(0, 40, 7)

    gather, _ = extract_avo_gather(
        cube=cube,
        inline_idx=il_idx,
        crossline_idx=xl_idx,
        offset_axis=offset_axis,
        angles=angles
    )

    # =================================================
    # AVO GATHER
    # =================================================
    st.markdown("##AVO Gather")

    fig = go.Figure(
        data=go.Heatmap(
            z=gather.T,
            colorscale="RdBu",
            reversescale=True,
            zmid=0
        )
    )
    fig.update_layout(
        title="AVO Gather (Offset vs Time)",
        xaxis_title="Offset / Angle",
        yaxis_title="Time",
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # =================================================
    # AVO CURVE
    # =================================================
    st.markdown("##AVO Curve")

    t_idx = st.slider(
        "Time Index",
        0,
        n_t - 1,
        n_t // 2,
        key="avo_time"
    )

    window = st.slider(
        "Time Window",
        1,
        20,
        5,
        key="avo_window"
    )

    offsets, amps = compute_avo_curve(
        gather,
        t_idx,
        window=window,
        method="mean"
    )

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=offsets,
        y=amps,
        mode="markers+lines",
        name="AVO Curve"
    ))
    fig.update_layout(
        xaxis_title="Offset (pseudo)",
        yaxis_title="Amplitude",
        height=450
    )
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # =================================================
    # AVO ATTRIBUTES
    # =================================================
    st.markdown("##AVO Attributes (A, B, C)")

    if st.button("Compute AVO Attributes"):
        A, B, C = compute_avo_attributes(gather, angles)

        st.session_state["avo_A"] = A
        st.session_state["avo_B"] = B
        st.session_state["avo_C"] = C

        col1, col2, col3 = st.columns(3)
        col1.image(A, caption="Intercept (A)", clamp=True)
        col2.image(B, caption="Gradient (B)", clamp=True)
        col3.image(C, caption="Curvature (C)", clamp=True)

    if all(k in st.session_state for k in ["avo_A", "avo_B", "avo_C"]):

        avo_class = classify_rutherford_williams(
            st.session_state["avo_A"],
            st.session_state["avo_B"]
        )

        st.session_state["avo_class"] = avo_class

        st.image(avo_class, caption="AVO Class I–IV", clamp=True)

        fig = plot_avo_crossplot(
            st.session_state["avo_A"],
            st.session_state["avo_B"],
            class_map=st.session_state.get("avo_class")
        )
        st.plotly_chart(fig, use_container_width=True)

        export_avo_volume(st.session_state["avo_A"], "Intercept_A")
        export_avo_volume(st.session_state["avo_B"], "Gradient_B")
        export_avo_volume(st.session_state["avo_class"], "AVO_Class")

    # ==========================================
    # EXPORT CSV
    # ==========================================
    export_avo_csv(offsets, amps, label=f"AVO_IL{il_idx}_XL{xl_idx}")