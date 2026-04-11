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
            colorscale="RdBu",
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
def interactive_2d_viewer(cube, header=None, key_prefix="viewer2d"):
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

    # ===============================
    # Amplitude clipping
    # ===============================
    clip_percentile = 99
    vm = np.percentile(data, clip_percentile)
    zmin, zmax = -vm, vm

    # ===============================
    # ORIENTATION FIX (SMART)
    # ===============================
    z_plot = data.T

    fig = go.Figure(go.Heatmap(
        z=z_plot,
        x=x_vals,
        y=y_vals,
        colorscale="RdBu",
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
def interactive_3d_viewer(cube, header=None, key_prefix="viewer3d"):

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
    col1, col2, col3 = st.columns(3)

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

    vm = np.percentile(np.abs(cube), 99)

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
            surfacecolor=inline_slice.T,
            colorscale="RdBu",
            cmin=-vm,
            cmax=vm,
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
            surfacecolor=crossline_slice.T,
            colorscale="RdBu",
            cmin=-vm,
            cmax=vm,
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
            surfacecolor=time_slice,
            colorscale="RdBu",
            cmin=-vm,
            cmax=vm,
            colorbar=dict(title="Amplitude"),
            opacity=0.9,
            name="Time Slice"
        ))

    # ======================================================
    # Layout
    # ======================================================
    # fig.update_layout(
    #     height=750,
    #     scene=dict(
    #         xaxis_title="Crossline",
    #         yaxis_title="Inline",
    #         zaxis_title="Time (ms)",
    #         zaxis=dict(autorange="reversed"),
    #         aspectmode="data"  # IMPORTANT: keep geometry realistic
    #     ),
    #     margin=dict(l=0, r=0, b=0, t=40)
    # )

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
# 3D INTERACTIVE ATTRIBUTE VIEWER (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_3d_attribute_viewer(
    cube,
    header=None,
    key_prefix="viewer3d",
    inline_numbers=None,
    xline_numbers=None
):
    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    if cube is None:
        st.error("Seismic cube is None")
        return
    if cube.ndim != 3:
        st.error(f"3D viewer requires 3D cube. Shape: {cube.shape}")
        return

    n_il, n_xl, n_t = cube.shape

    # --- Inline / crossline handling ---
    if inline_numbers is not None:
        inlines = np.asarray(inline_numbers)
    elif header is not None and "inlines" in header and header["inlines"] is not None:
        inlines = np.asarray(header["inlines"])
    elif header is not None and "inline_range" in header:
        start, end = header["inline_range"]
        inlines = np.linspace(start, end, n_il, dtype=int)
    else:
        inlines = np.arange(n_il)

    if xline_numbers is not None:
        crosslines = np.asarray(xline_numbers)
    elif header is not None and "crosslines" in header and header["crosslines"] is not None:
        crosslines = np.asarray(header["crosslines"])
    elif header is not None and "crossline_range" in header:
        start, end = header["crossline_range"]
        crosslines = np.linspace(start, end, n_xl, dtype=int)
    else:
        crosslines = np.arange(n_xl)

    dt = header.get("sample_interval_ms", 1.0) if header is not None else 1.0
    times = np.arange(n_t) * dt

    # --- Slice selectors ---
    col1, col2, col3 = st.columns(3)
    with col1:
        selected_inline = st.select_slider(
            "Inline", options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key=f"{key_prefix}_il"
        )
        il = np.where(inlines == selected_inline)[0][0]

    with col2:
        selected_crossline = st.select_slider(
            "Crossline", options=crosslines.tolist(),
            value=crosslines[len(crosslines)//2],
            key=f"{key_prefix}_xl"
        )
        xl = np.where(crosslines == selected_crossline)[0][0]

    with col3:
        selected_time = st.slider(
            "Time (ms)", float(times.min()), float(times.max()),
            float(times[len(times)//2]),
            key=f"{key_prefix}_t"
        )
        t = int(np.argmin(np.abs(times - selected_time)))

    # --- Display checkboxes ---
    st.markdown("### Display Planes")
    c1, c2, c3 = st.columns(3)
    with c1: show_inline = st.checkbox("Show Inline", value=True, key=f"{key_prefix}_show_il")
    with c2: show_crossline = st.checkbox("Show Crossline", value=True, key=f"{key_prefix}_show_xl")
    with c3: show_time = st.checkbox("Show Time Slice", value=True, key=f"{key_prefix}_show_t")

    # --- Extract slices ---
    inline_slice = np.ascontiguousarray(cube[il, :, :])
    crossline_slice = np.ascontiguousarray(cube[:, xl, :])
    time_slice = np.ascontiguousarray(cube[:, :, t])

    # --- Scale ---
    vm = np.percentile(np.abs(cube), 99)

    # --- Plot ---
    fig = go.Figure()
    colorscale_default = "RdBu"

    if show_inline:
        X_il = np.tile(crosslines, (n_t, 1))
        Y_il = np.full((n_t, n_xl), inlines[il])
        Z_il = np.tile(times[:, None], (1, n_xl))
        fig.add_trace(go.Surface(
            x=X_il, y=Y_il, z=Z_il,
            surfacecolor=inline_slice.T,
            colorscale=colorscale_default, cmin=-vm, cmax=vm,
            opacity=0.85, name="Inline"
        ))

    if show_crossline:
        X_xl = np.full((n_t, n_il), crosslines[xl])
        Y_xl = np.tile(inlines, (n_t, 1))
        Z_xl = np.tile(times[:, None], (1, n_il))
        fig.add_trace(go.Surface(
            x=X_xl, y=Y_xl, z=Z_xl,
            surfacecolor=crossline_slice.T,
            colorscale=colorscale_default, cmin=-vm, cmax=vm,
            opacity=0.85, name="Crossline"
        ))

    if show_time:
        X_t = np.tile(crosslines, (n_il, 1))
        Y_t = np.tile(inlines[:, None], (1, n_xl))
        Z_t = np.full((n_il, n_xl), times[t])
        fig.add_trace(go.Surface(
            x=X_t, y=Y_t, z=Z_t,
            surfacecolor=time_slice,
            colorscale=colorscale_default, cmin=-vm, cmax=vm,
            colorbar=dict(title="Amplitude"),
            opacity=0.9, name="Time Slice"
        ))

    # --- Layout ---
    fig.update_layout(
        height=750,
        scene=dict(
            xaxis_title="Crossline",
            yaxis_title="Inline",
            zaxis_title="Time (ms)",
            zaxis=dict(autorange="reversed"),
            aspectmode="data"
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
    cmap="RdBu",
    vmin=None,
    vmax=None,
    slice_type=None,
    slice_index=None
):

    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st


    if cube is None:

        st.error("No data")

        return


    # ==========================================
    # TRUE 2D SEISMIC
    # ==========================================

    if cube.ndim == 2:

        n_tr, n_t = cube.shape


        traces = np.arange(n_tr)

        dt = 1.0


        if header:

            dt = header.get("sample_interval_ms", 1.0)


        times = header.get("times", np.arange(n_t))


        data = cube


        x_vals = traces

        y_vals = times


        title = "2D Seismic / Attribute"

        x_label = "Trace"

        y_label = "Time (ms)"


    # ==========================================
    # 3D SEISMIC
    # ==========================================

    elif cube.ndim == 3:


        n_il, n_xl, n_t = cube.shape


        if header:

            inlines = header.get("inlines", np.arange(n_il))

            crosslines = header.get("crosslines", np.arange(n_xl))

            dt = header.get("sample_interval_ms", 1.0)

        else:

            inlines = np.arange(n_il)

            crosslines = np.arange(n_xl)

            dt = 1.0


        times = np.arange(n_t) * dt


        if slice_type == "Inline":

            data = cube[slice_index,:,:]

            x_vals = crosslines

            y_vals = times

            title = f"Inline {slice_index}"

            x_label = "Crossline"

            y_label = "Time"


        elif slice_type == "Crossline":

            data = cube[:,slice_index,:]

            x_vals = inlines

            y_vals = times

            title = f"Crossline {slice_index}"

            x_label = "Inline"

            y_label = "Time"


        else:

            data = cube[:,:,slice_index]

            x_vals = inlines

            y_vals = crosslines

            title = f"Time Slice {slice_index}"

            x_label = "Inline"

            y_label = "Crossline"


    else:

        st.error("Invalid dimension")

        return


    # ==========================================
    # CLIP
    # ==========================================

    if vmin is None:

        vm = np.percentile(np.abs(data),99)

        vmin,vmax = -vm,vm


    # ==========================================
    # PLOT
    # ==========================================

    fig = go.Figure()

    fig.add_trace(

        go.Heatmap(

            z=data.T,

            x=x_vals,

            y=y_vals,

            colorscale=cmap,

            reversescale=True,

            zmin=vmin,

            zmax=vmax

        )

    )


    fig.update_layout(

        title=title,

        xaxis_title=x_label,

        yaxis_title=y_label,

        height=700

    )


    fig.update_yaxes(autorange="reversed")


    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    st.plotly_chart(fig, use_container_width=True)


# =====================================================
# 3D INTERACTIVE GEOBODY VIEWER (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_3d_geobody_viewer(cube, mask=None, header=None, key_prefix="geo3d"):

    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    if cube is None:
        st.error("Cube is None")
        return

    if cube.ndim != 3:
        st.error(f"Requires 3D cube. Shape: {cube.shape}")
        return

    n_il, n_xl, n_t = cube.shape

    # ==============================
    # HEADER
    # ==============================
    if header is not None:
        inlines = np.asarray(header.get("inlines", np.arange(n_il)))
        crosslines = np.asarray(header.get("crosslines", np.arange(n_xl)))
        dt = header.get("sample_interval_ms", 1.0)
    else:
        inlines = np.arange(n_il)
        crosslines = np.arange(n_xl)
        dt = 1.0

    times = np.arange(n_t) * dt

    # ==============================
    # MODE
    # ==============================
    mode = st.radio(
        "Visualization Mode",
        ["Slice + Geobody", "Geobody 3D"],
        horizontal=True
    )

    # ==============================
    # SLICE CONTROL (FIXED)
    # ==============================
    col1, col2, col3 = st.columns(3)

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

    # ==============================
    # SLICE DATA
    # ==============================
    inline_slice = cube[il, :, :]
    crossline_slice = cube[:, xl, :]
    time_slice = cube[:, :, t]

    vm = np.percentile(np.abs(cube), 99)

    fig = go.Figure()

    # =====================================================
    # MODE 1: SLICE + GEOBODY OVERLAY
    # =====================================================
    if mode == "Slice + Geobody":

        show_geo = st.checkbox("Show Geobody Overlay", value=True)

        # INLINE
        X_il = np.tile(crosslines, (n_t, 1))
        Y_il = np.full((n_t, n_xl), inlines[il])
        Z_il = np.tile(times[:, None], (1, n_xl))

        fig.add_trace(go.Surface(
            x=X_il, y=Y_il, z=Z_il,
            surfacecolor=inline_slice.T,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            showscale=False,
            opacity=0.85,
            name="Inline"
        ))

        if mask is not None and show_geo:
            fig.add_trace(go.Surface(
                x=X_il, y=Y_il, z=Z_il,
                surfacecolor=mask[il, :, :].T,
                colorscale=[[0, "rgba(0,0,0,0)"], [1, "red"]],
                showscale=False,
                opacity=0.5,
                name="Geobody Inline"
            ))

        # CROSSLINE
        X_xl = np.full((n_t, n_il), crosslines[xl])
        Y_xl = np.tile(inlines, (n_t, 1))
        Z_xl = np.tile(times[:, None], (1, n_il))

        fig.add_trace(go.Surface(
            x=X_xl, y=Y_xl, z=Z_xl,
            surfacecolor=crossline_slice.T,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            showscale=False,
            opacity=0.85,
            name="Crossline"
        ))

        if mask is not None and show_geo:
            fig.add_trace(go.Surface(
                x=X_xl, y=Y_xl, z=Z_xl,
                surfacecolor=mask[:, xl, :].T,
                colorscale=[[0, "rgba(0,0,0,0)"], [1, "yellow"]],
                showscale=False,
                opacity=0.5,
                name="Geobody XL"
            ))

        # TIME SLICE
        X_t = np.tile(crosslines, (n_il, 1))
        Y_t = np.tile(inlines[:, None], (1, n_xl))
        Z_t = np.full((n_il, n_xl), times[t])

        fig.add_trace(go.Surface(
            x=X_t, y=Y_t, z=Z_t,
            surfacecolor=time_slice,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            opacity=0.9,
            name="Time"
        ))

        if mask is not None and show_geo:
            fig.add_trace(go.Surface(
                x=X_t, y=Y_t, z=Z_t,
                surfacecolor=mask[:, :, t],
                colorscale=[[0, "rgba(0,0,0,0)"], [1, "lime"]],
                showscale=False,
                opacity=0.6,
                name="Geobody Time"
            ))

    # =====================================================
    # MODE 2: TRUE 3D GEOBODY
    # =====================================================
    else:

        if mask is None:
            st.warning("No geobody mask available")
            return

        st.markdown("### 🔴 Geobody 3D Rendering")

        density = st.slider("Sampling Density (%)", 1, 100, 20)

        coords = np.argwhere(mask)

        # downsample biar tidak berat
        step = max(1, int(100 / density))
        coords = coords[::step]

        fig.add_trace(go.Scatter3d(
            x=coords[:,1],
            y=coords[:,0],
            z=coords[:,2],
            mode='markers',
            marker=dict(
                size=2,
                color='red',
                opacity=0.7
            ),
            name="Geobody"
        ))

    # =====================================================
    # LAYOUT
    # =====================================================
    fig.update_layout(
        height=750,
        scene=dict(
            xaxis_title="Crossline",
            yaxis_title="Inline",
            zaxis_title="Time",
            zaxis=dict(autorange="reversed"),
            aspectmode="data"
        ),
        margin=dict(l=0, r=0, b=0, t=40)
    )

    st.plotly_chart(fig, use_container_width=True)


def interactive_3d_geobody_viewer_new(
    cube,
    mask=None,
    header=None,
    key_prefix="geobody3d",
    inline_numbers=None,
    xline_numbers=None
):
    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    if cube is None:
        st.error("Cube is None")
        return

    if cube.ndim != 3:
        st.error(f"Requires 3D cube. Got: {cube.shape}")
        return

    n_il, n_xl, n_t = cube.shape

    # ==========================================
    # INLINE / XLINE / TIME
    # ==========================================
    if inline_numbers is not None:
        inlines = np.asarray(inline_numbers)
    elif header and "inlines" in header:
        inlines = np.asarray(header["inlines"])
    else:
        inlines = np.arange(n_il)

    if xline_numbers is not None:
        crosslines = np.asarray(xline_numbers)
    elif header and "crosslines" in header:
        crosslines = np.asarray(header["crosslines"])
    else:
        crosslines = np.arange(n_xl)

    dt = header.get("sample_interval_ms", 1.0) if header else 1.0
    times = np.arange(n_t) * dt

    # ==========================================
    # 🔥 Z EXAGGERATION (VISUAL ONLY - BENAR)
    # ==========================================
    with st.expander("⚙️ Navigation & Z Scale", expanded=False):

        # ==========================================
        # Z EXAGGERATION
        # ==========================================
        z_mode = st.radio(
            "Z Scale Mode",
            ["Auto", "Manual"],
            horizontal=True,
            key=f"{key_prefix}_zmode"
        )

        if z_mode == "Auto":
            z_exag = 1.5
        else:
            z_exag = st.slider(
                "Vertical Exaggeration",
                0.1, 2.0, 0.5,
                key=f"{key_prefix}_zscale"
            )

        # ==========================================
        # SLIDER
        # ==========================================
        col1, col2, col3 = st.columns(3)

        with col1:
            selected_inline = st.select_slider(
                "Inline", options=inlines.tolist(),
                value=inlines[len(inlines)//2],
                key=f"{key_prefix}_il"
            )
            il = np.where(inlines == selected_inline)[0][0]

        with col2:
            selected_crossline = st.select_slider(
                "Crossline", options=crosslines.tolist(),
                value=crosslines[len(crosslines)//2],
                key=f"{key_prefix}_xl"
            )
            xl = np.where(crosslines == selected_crossline)[0][0]

        with col3:
            selected_time = st.slider(
                "Time (ms)",
                float(times.min()), float(times.max()),
                float(times[len(times)//2]),
                key=f"{key_prefix}_t"
            )
            t = int(np.argmin(np.abs(times - selected_time)))

    # ==========================================
    # DISPLAY CONTROL
    # ==========================================
    with st.expander("🧭 Display Control", expanded=False):

        c1, c2, c3, c4 = st.columns(4)

        with c1: show_inline = st.checkbox("Inline", True, key=f"{key_prefix}_show_il")
        with c2: show_crossline = st.checkbox("Crossline", True, key=f"{key_prefix}_show_xl")
        with c3: show_time = st.checkbox("Time Slice", True, key=f"{key_prefix}_show_t")
        with c4: show_body = st.checkbox("Geobody", True, key=f"{key_prefix}_show_body")

        opacity_body = st.slider("Geobody Opacity", 0.05, 1.0, 0.3)

    # ==========================================
    # DATA
    # ==========================================
    inline_slice = cube[il, :, :]
    crossline_slice = cube[:, xl, :]
    time_slice = cube[:, :, t]

    vm = np.percentile(np.abs(cube), 99)

    fig = go.Figure()

    # ==========================================
    # INLINE
    # ==========================================
    if show_inline:
        X = np.tile(crosslines, (n_t, 1))
        Y = np.full((n_t, n_xl), inlines[il])
        Z = np.tile(times[:, None], (1, n_xl))

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=inline_slice.T,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            opacity=0.85,
            name="Inline"
        ))

    # ==========================================
    # CROSSLINE
    # ==========================================
    if show_crossline:
        X = np.full((n_t, n_il), crosslines[xl])
        Y = np.tile(inlines, (n_t, 1))
        Z = np.tile(times[:, None], (1, n_il))

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=crossline_slice.T,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            opacity=0.85,
            name="Crossline"
        ))

    # ==========================================
    # TIME SLICE
    # ==========================================
    if show_time:
        X = np.tile(crosslines, (n_il, 1))
        Y = np.tile(inlines[:, None], (1, n_xl))
        Z = np.full((n_il, n_xl), times[t])

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=time_slice,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            opacity=0.9,
            name="Time"
        ))

    # ==========================================
    # GEOBODY
    # ==========================================
    if show_body and mask is not None:

        with st.expander("🧱 Geobody Rendering", expanded=False):

            mode = st.radio(
                "Geobody Display Mode",
                ["Fast (Scatter)", "Dense (Voxel)"],
                horizontal=True,
                key=f"{key_prefix}_mode"
            )

            inds = np.argwhere(mask)

            if len(inds) == 0:
                st.warning("No geobody voxels found")
                return

            il_idx, xl_idx, t_idx = inds[:, 0], inds[:, 1], inds[:, 2]

            x = crosslines[xl_idx]
            y = inlines[il_idx]
            z = times[t_idx]

            if mode == "Fast (Scatter)":
                max_points = st.slider("Max Points", 10000, 200000, 50000)

                if len(x) > max_points:
                    idx = np.random.choice(len(x), max_points, replace=False)
                    x, y, z = x[idx], y[idx], z[idx]

                fig.add_trace(go.Scatter3d(
                    x=x, y=y, z=z,
                    mode='markers',
                    marker=dict(size=2, color="lime", opacity=0.8),
                    name="Geobody"
                ))

            else:
                max_points = st.slider("Max Voxels", 50000, 500000, 200000)

                if len(x) > max_points:
                    idx = np.random.choice(len(x), max_points, replace=False)
                    x, y, z = x[idx], y[idx], z[idx]

                fig.add_trace(go.Scatter3d(
                    x=x, y=y, z=z,
                    mode='markers',
                    marker=dict(size=4, symbol="square", color="lime", opacity=0.9),
                    name="Geobody Dense"
                ))

    # ==========================================
    # LAYOUT (VISUAL FIX)
    # ==========================================
    fig.update_layout(
        height=750,
        scene=dict(
            xaxis_title="Crossline",
            yaxis_title="Inline",
            zaxis_title="Time (ms)",

            zaxis=dict(autorange="reversed"),

            aspectmode="manual",
            aspectratio=dict(
                x=1,
                y=1,
                z=max(0.2, z_exag)  # 🔥 prevent terlalu gepeng
            ),

            # 🔥 FIX CUTTING
            domain=dict(x=[0, 1], y=[0, 1]),

            # 🔥 CAMERA FIX (INI KUNCI)
            camera=dict(
                eye=dict(x=1.6, y=1.6, z=1.2)
            )
        ),
        margin=dict(l=0, r=0, b=0, t=40)
    )

    st.plotly_chart(fig, use_container_width=True)