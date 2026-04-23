# =====================================================
# 3D INTERACTIVE ATTRIBUTE VIEWER (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_3d_attribute_viewer(cube, header=None, key_prefix="viewer3d", gain=1.0):

    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    if cube is None:
        st.error("Seismic cube is None")
        return

    if cube.ndim != 3:
        st.error(f"3D viewer requires 3D cube. Current shape: {cube.shape}")
        return

    n_il, n_xl, n_t = cube.shape

    # ======================================================
    # Header handling
    # ======================================================
    if header is not None:

        if "inlines" in header and header["inlines"] is not None:
            inlines = np.asarray(header["inlines"])
        elif "inline_range" in header:
            start, end = header["inline_range"]
            inlines = np.linspace(start, end, n_il, dtype=int)
        else:
            inlines = np.arange(n_il)

        if "crosslines" in header and header["crosslines"] is not None:
            crosslines = np.asarray(header["crosslines"])
        elif "crossline_range" in header:
            start, end = header["crossline_range"]
            crosslines = np.linspace(start, end, n_xl, dtype=int)
        else:
            crosslines = np.arange(n_xl)

        dt = header.get("sample_interval_ms", 1.0)

    else:
        inlines = np.arange(n_il)
        crosslines = np.arange(n_xl)
        dt = 1.0

    times = np.arange(n_t) * dt

    # st.subheader("3D Seismic Viewer")

    # ======================================================
    # Slice Controls
    # ======================================================
    col1, col2, col3, col4= st.columns(4)

    with col1:
        selected_inline = st.select_slider(
            "Inline",
            options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key=f"{key_prefix}_il"
        )
        il = np.where(inlines == selected_inline)[0][0]

    with col2:
        selected_crossline = st.select_slider(
            "Crossline",
            options=crosslines.tolist(),
            value=crosslines[len(crosslines)//2],
            key=f"{key_prefix}_xl"
        )
        xl = np.where(crosslines == selected_crossline)[0][0]

    with col3:
        selected_time = st.slider(
            "Time (ms)",
            float(times.min()),
            float(times.max()),
            float(times[len(times)//2]),
            key=f"{key_prefix}_t"
        )
        t = int(np.argmin(np.abs(times - selected_time)))
    with col4:
        gain = st.select_slider(
            "Amplitude Gain",
            options=[0.5, 1.0, 1.5, 2.0, 3.0],
            value=1.0,
            key=f"{key_prefix}_gain"
        )
    colorscale_map = {
        "Seismic (Classic)": "rdbu",
        "Balanced": "balance",
        "Coolwarm": "rdylbu",
        "Gray Scale": "gray",
        "Viridis": "viridis",
        "Turbo": "turbo"
    }

    colorscale_ui = st.selectbox(
        "Colorscale",
        list(colorscale_map.keys()),
        index=0,
        key=f"{key_prefix}_colorscale"
    )

    colorscale = colorscale_map[colorscale_ui]
    center_zero = st.toggle("Center Zero (Seismic Mode)", value=True, key=f"{key_prefix}_center_zero")
    
    # ======================================================
    # Display Options
    # ======================================================
    st.markdown("### Display Planes")

    c1, c2, c3 = st.columns(3)

    with c1:
        show_inline = st.checkbox("Show Inline", value=True, key=f"{key_prefix}_show_il")

    with c2:
        show_crossline = st.checkbox("Show Crossline", value=True, key=f"{key_prefix}_show_xl")

    with c3:
        show_time = st.checkbox("Show Time Slice", value=True, key=f"{key_prefix}_show_t")

    # ======================================================
    # Extract slices
    # ======================================================
    inline_slice = cube[il, :, :]
    crossline_slice = cube[:, xl, :]
    time_slice = cube[:, :, t]

    cube_scaled = cube * gain

    vm = np.percentile(np.abs(cube_scaled), 99)

    if center_zero:
        cmin, cmax = -vm, vm
    else:
        cmin, cmax = cube_scaled.min(), cube_scaled.max()

    fig = go.Figure()

    # ======================================================
    # INLINE PLANE
    # ======================================================
    if show_inline:

        X_il = np.tile(crosslines, (n_t, 1))
        Y_il = np.full((n_t, n_xl), inlines[il])
        Z_il = np.tile(times[:, None], (1, n_xl))

        fig.add_trace(go.Surface(
            x=X_il,
            y=Y_il,
            z=Z_il,
            surfacecolor=inline_slice.T * gain,
            colorscale=colorscale,
            cmin=cmin,
            cmax=cmax,
            showscale=False,
            opacity=0.85,
            name="Inline"
        ))

    # ======================================================
    # CROSSLINE PLANE
    # ======================================================
    if show_crossline:

        X_xl = np.full((n_t, n_il), crosslines[xl])
        Y_xl = np.tile(inlines, (n_t, 1))
        Z_xl = np.tile(times[:, None], (1, n_il))

        fig.add_trace(go.Surface(
            x=X_xl,
            y=Y_xl,
            z=Z_xl,
            surfacecolor=crossline_slice.T * gain,
            colorscale=colorscale,
            cmin=cmin,
            cmax=cmax,
            showscale=False,
            opacity=0.85,
            name="Crossline"
        ))

    # ======================================================
    # TIME SLICE PLANE
    # ======================================================
    if show_time:

        X_t = np.tile(crosslines, (n_il, 1))
        Y_t = np.tile(inlines[:, None], (1, n_xl))
        Z_t = np.full((n_il, n_xl), times[t])

        fig.add_trace(go.Surface(
            x=X_t,
            y=Y_t,
            z=Z_t,
            surfacecolor=time_slice * gain,
            colorscale=colorscale,
            cmin=cmin,
            cmax=cmax,
            colorbar=dict(title="Amplitude"),
            opacity=0.9,
            name="Time Slice"
        ))

    fig.update_layout(
        height=750,
        scene=dict(
            xaxis_title="Crossline",
            yaxis_title="Inline",
            zaxis_title="Time (ms)",

            # 🔥 penting
            zaxis=dict(autorange="reversed"),

            # 🔥 ubah ini
            aspectmode="manual",
            aspectratio=dict(
                x=1,
                y=1,
                z=1.5  # 👉 adjust ini (0.2 - 0.6 biasanya enak)
            ),

            # 🔥 optional tapi bagus
            camera=dict(
                eye=dict(x=1.6, y=1.6, z=1.2)
            ),

            # 🔥 anti kepotong
            domain=dict(x=[0, 1], y=[0, 1]),
        ),
        margin=dict(l=0, r=0, b=0, t=40)
    )

    st.plotly_chart(fig, use_container_width=True)


# =====================================================
# 2D INTERACTIVE ATTRIBUTE VIEWER (SUPPORT 2D & 3D)
# =====================================================
def interactive_2d_attr_viewer(
    cube,
    header=None,
    key_prefix="attr2d"
):
    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    if cube is None:
        st.error("No data")
        return

    # ==========================================
    # DETECT 2D / 3D
    # ==========================================
    if cube.ndim == 2:
        n_tr, n_t = cube.shape
        data = cube
        x_vals = np.arange(n_tr)
        y_vals = np.arange(n_t)
        title = "2D Attribute"
        x_label = "Trace"
        y_label = "Time"

    elif cube.ndim == 3:
        n_il, n_xl, n_t = cube.shape
        header = header or {}

        inlines = np.asarray(header.get("inlines", np.arange(n_il)))
        crosslines = np.asarray(header.get("crosslines", np.arange(n_xl)))
        times = np.arange(n_t) * header.get("sample_interval_ms", 1.0)

        slice_type = st.radio(
            "Slice Type",
            ["Inline", "Crossline", "Time"],
            horizontal=True,
            key=f"{key_prefix}_slice_type"
        )

        if slice_type == "Inline":
            selected = st.select_slider("Inline", inlines.tolist(), key=f"{key_prefix}_il")
            idx = np.where(inlines == selected)[0][0]
            data = cube[idx, :, :]
            x_vals, y_vals = crosslines, times
            title = f"Inline {selected}"
            x_label, y_label = "Crossline", "Time"

        elif slice_type == "Crossline":
            selected = st.select_slider("Crossline", crosslines.tolist(), key=f"{key_prefix}_xl")
            idx = np.where(crosslines == selected)[0][0]
            data = cube[:, idx, :]
            x_vals, y_vals = inlines, times
            title = f"Crossline {selected}"
            x_label, y_label = "Inline", "Time"

        else:
            t = st.slider(
                "Time (ms)",
                float(times.min()),
                float(times.max()),
                float(times[len(times)//2]),
                key=f"{key_prefix}_t"
            )
            idx = int(np.argmin(np.abs(times - t)))
            data = cube[:, :, idx]
            x_vals, y_vals = inlines, crosslines
            title = f"Time Slice {t:.1f} ms"
            x_label, y_label = "Inline", "Crossline"

        gain = st.select_slider(
            "Amplitude Gain",
            options=[0.5, 1.0, 1.5, 2.0, 3.0],
            value=1.0,
            key=f"{key_prefix}_gain"
        )

        colorscale_map = {
            "Seismic (Classic)": "rdbu",
            "Balanced": "balance",
            "Coolwarm": "rdylbu",
            "Gray Scale": "gray",
            "Viridis": "viridis",
            "Turbo": "turbo"
        }

        colorscale_ui = st.selectbox(
            "Colorscale",
            list(colorscale_map.keys()),
            index=0,
            key=f"{key_prefix}_colorscale"
        )

        colorscale = colorscale_map[colorscale_ui]
        center_zero = st.toggle("Center Zero (Seismic Mode)", value=True, key=f"{key_prefix}_center_zero")

    else:
        st.error("Invalid cube dimension")
        return


    # ==========================================
    # PROCESS DATA
    # ==========================================
    data = data * gain

    clip_percentile = 99
    vm = np.percentile(np.abs(data), clip_percentile)

    if center_zero:
        vmin, vmax = -vm, vm
    else:
        vmin, vmax = data.min(), data.max()

    # ==========================================
    # PLOT
    # ==========================================
    fig = go.Figure(go.Heatmap(
        z=data.T,
        x=x_vals,
        y=y_vals,
        colorscale=colorscale,
        reversescale=True,
        zmin=vmin,
        zmax=vmax,
        colorbar=dict(title="Amplitude")
    ))

    fig.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title=y_label,
        height=650,
        margin=dict(l=40, r=40, t=60, b=40)
    )

    fig.update_yaxes(autorange="reversed")

    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")