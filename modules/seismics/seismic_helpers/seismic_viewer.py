import streamlit as st
import numpy as np
import plotly.graph_objects as go

# =====================================================
# 2D INTERACTIVE VIEWER (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_2d_viewer_old(cube, header=None, key_prefix="viewer2d"):
    """
    Interactive 2D seismic viewer
    Expected cube shape: (inline, crossline, time)
    """

    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    # ===============================
    # Validate cube
    # ===============================
    if cube is None:
        st.error("Cube is None")
        return

    if len(cube.shape) != 3:
        st.error(f"Cube must be 3D. Current shape: {cube.shape}")
        return

    n_il, n_xl, n_t = cube.shape

    # ===============================
    # HEADER HANDLING (ROBUST)
    # ===============================
    if header is not None:

        # INLINE
        if "inlines" in header and header["inlines"] is not None:
            inlines = np.asarray(header["inlines"])
        elif "inline_range" in header:
            start, end = header["inline_range"]
            inlines = np.linspace(start, end, n_il, dtype=int)
        else:
            inlines = np.arange(n_il)

        # CROSSLINE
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

    # ===============================
    # Slice Type
    # ===============================
    slice_type = st.radio(
        "Slice Type",
        ["Inline", "Crossline", "Time Slice"],
        horizontal=True,
        key=f"{key_prefix}_slice_type"
    )

    # ===============================
    # INLINE SLICE
    # ===============================
    if slice_type == "Inline":

        selected_inline = st.select_slider(
            "Inline",
            options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key=f"{key_prefix}_inline"
        )

        il_idx = np.where(inlines == selected_inline)[0][0]
        data = cube[il_idx, :, :]

        x_vals = crosslines
        y_vals = times

        title = f"Inline {selected_inline}"
        x_label = "Crossline"
        y_label = "Time (ms)"

    # ===============================
    # CROSSLINE SLICE
    # ===============================
    elif slice_type == "Crossline":

        selected_crossline = st.select_slider(
            "Crossline",
            options=crosslines.tolist(),
            value=crosslines[len(crosslines)//2],
            key=f"{key_prefix}_crossline"
        )

        xl_idx = np.where(crosslines == selected_crossline)[0][0]
        data = cube[:, xl_idx, :]

        x_vals = inlines
        y_vals = times

        title = f"Crossline {selected_crossline}"
        x_label = "Inline"
        y_label = "Time (ms)"

    # ===============================
    # TIME SLICE
    # ===============================
    else:

        selected_time = st.slider(
            "Time (ms)",
            float(times.min()),
            float(times.max()),
            float(times[len(times)//2]),
            key=f"{key_prefix}_time"
        )

        t_idx = int(np.argmin(np.abs(times - selected_time)))
        data = cube[:, :, t_idx]

        x_vals = inlines
        y_vals = crosslines

        title = f"Time Slice {selected_time:.1f} ms"
        x_label = "Inline"
        y_label = "Crossline"

    colorscale = st.selectbox(
        "Colorscale",
        ["RdBu", "Seismic", "Gray", "Viridis", "Jet", "Turbo"],
        index=0
    )

    # ===============================
    # Amplitude Clipping
    # ===============================
    clip_percentile = 99
    vm = np.percentile(data, clip_percentile)
    zmin = -vm
    zmax = vm

    # ===============================
    # Aspect Ratio Calculation
    # ===============================
    aspect_ratio = len(x_vals) / len(y_vals)

    # ===============================
    # Plot
    # ===============================
    fig = go.Figure()

    fig.add_trace(
        go.Heatmap(
            z=data.T,
            x=x_vals,
            y=y_vals,
            colorscale=colorscale,
            reversescale=True,
            zmin=zmin,
            zmax=zmax,
            colorbar=dict(title="Amplitude")
        )
    )

    fig.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title=y_label,
        height=650,
        margin=dict(l=40, r=40, t=60, b=40)
    )

    # Seismic convention: time downward
    if slice_type in ["Inline", "Crossline"]:
        fig.update_yaxes(autorange="reversed")

    # Preserve natural geometry (no ugly stretch)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    st.plotly_chart(fig, use_container_width=True)


# =====================================================
# 2D INTERACTIVE VIEWER NEW (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_2d_viewer(cube, header=None, key_prefix="viewer2d", gain=1.0):
    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    # ===============================
    # Detect 2D or 3D
    # ===============================
    if cube.ndim == 2:
        # 2D line: n_trace x n_sample
        n_tr, n_t = cube.shape
        x_vals = np.arange(n_tr)      # Trace number
        y_vals = np.arange(n_t)       # Sample / Time
        data = cube
        is_2d = True
        title = "2D Line"
        x_label, y_label = "Trace Number", "Sample / Time"
    elif cube.ndim == 3:
        # 3D cube: n_il x n_xl x n_t
        n_il, n_xl, n_t = cube.shape
        times = np.arange(n_t) * header.get("sample_interval_ms", 1.0) if header else np.arange(n_t)
        inlines = np.asarray(header.get("inlines", np.arange(n_il))) if header else np.arange(n_il)
        crosslines = np.asarray(header.get("crosslines", np.arange(n_xl))) if header else np.arange(n_xl)
        is_2d = False
    else:
        st.error(f"Unsupported cube shape: {cube.shape}")
        return

    # ===============================
    # Slice type only for 3D
    # ===============================
    if not is_2d:
        slice_type = st.radio(
            "Slice Type",
            ["Inline", "Crossline", "Time Slice"],
            horizontal=True,
            key=f"{key_prefix}_slice_type"
        )

        if slice_type == "Inline":
            selected_inline = st.select_slider(
                "Inline",
                options=inlines.tolist(),
                value=inlines[len(inlines)//2],
                key=f"{key_prefix}_inline"
            )
            il_idx = np.where(inlines == selected_inline)[0][0]
            data = cube[il_idx, :, :]
            x_vals, y_vals = crosslines, times
            x_label, y_label = "Crossline", "Time (ms)"
            title = f"Inline {selected_inline}"

        elif slice_type == "Crossline":
            selected_crossline = st.select_slider(
                "Crossline",
                options=crosslines.tolist(),
                value=crosslines[len(crosslines)//2],
                key=f"{key_prefix}_crossline"
            )
            xl_idx = np.where(crosslines == selected_crossline)[0][0]
            data = cube[:, xl_idx, :]
            x_vals, y_vals = inlines, times
            x_label, y_label = "Inline", "Time (ms)"
            title = f"Crossline {selected_crossline}"

        else:  # Time Slice
            selected_time = st.slider(
                "Time (ms)",
                float(times.min()),
                float(times.max()),
                float(times[len(times)//2]),
                key=f"{key_prefix}_time"
            )
            t_idx = int(np.argmin(np.abs(times - selected_time)))
            data = cube[:, :, t_idx]
            x_vals, y_vals = inlines, crosslines
            x_label, y_label = "Inline", "Crossline"
            title = f"Time Slice {selected_time:.1f} ms"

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
    # ===============================
    # Amplitude clipping
    # ===============================
    clip_percentile = 99
    data = data * gain

    vm = np.percentile(np.abs(data), clip_percentile)

    if center_zero:
        zmin, zmax = -vm, vm
    else:
        zmin, zmax = data.min(), data.max()
    # ===============================
    # ORIENTATION FIX (SMART)
    # ===============================
    z_plot = data.T

    fig = go.Figure(go.Heatmap(
        z=z_plot,
        x=x_vals,
        y=y_vals,
        colorscale=colorscale,
        reversescale=True,
        zmin=zmin,
        zmax=zmax,
        colorbar=dict(title="Amplitude")
    ))

    fig.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title=y_label,
        height=650,
        margin=dict(l=40, r=40, t=60, b=40)
    )

    # time downward
    fig.update_yaxes(autorange="reversed")

    # untuk 2D line, jangan paksa aspect ratio
    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")


# =====================================================
# 3D INTERACTIVE VIEWER (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_3d_viewer(cube, header=None, key_prefix="viewer3d", gain=1.0):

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