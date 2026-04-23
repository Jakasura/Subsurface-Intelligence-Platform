import numpy as np
import plotly.graph_objects as go
import streamlit as st

def safe_axis(header, key, size):
    arr = header.get(key)
    if arr is None:
        return np.arange(size)
    arr = np.asarray(arr)
    if len(arr) != size:
        return np.arange(size)
    return arr

def build_axes(header, shape):
    n_il, n_xl, n_t = shape

    inlines = np.asarray(header.get("inlines", np.arange(n_il)))
    crosslines = np.asarray(header.get("crosslines", np.arange(n_xl)))

    if "times" in header:
        times = np.asarray(header["times"])
    elif "sample_interval_ms" in header:
        dt = header["sample_interval_ms"]
        times = np.arange(n_t) * dt
    else:
        times = np.arange(n_t)

    return inlines, crosslines, times

def interactive_2d_viewer(cube, header=None, key_prefix="spectral_viewer2d"):

    header = header or {}

    # ===============================
    # FIX: GET dt (IMPORTANT)
    # ===============================
    dt = header.get("sample_interval_ms", 1)

    # ===============================
    # Detect 2D or 3D
    # ===============================
    if cube.ndim == 2:

        n_tr, n_t = cube.shape

        if "x_axis" in header and "y_axis" in header:
            x_vals = np.asarray(header["x_axis"])
            y_vals = np.asarray(header["y_axis"])
            x_label = header.get("x_label", "X")
            y_label = header.get("y_label", "Y")
        else:
            x_vals = np.arange(n_tr)
            y_vals = np.arange(n_t) * dt
            x_label = "Trace"
            y_label = "Time (ms)"

        data = cube
        title = "2D Slice"
        is_2d = True

    elif cube.ndim == 3:

        n_il, n_xl, n_t = cube.shape

        inlines, crosslines, times = build_axes(header, cube.shape)

        is_2d = False

    else:
        st.error(f"Unsupported cube shape: {cube.shape}")
        return

    # ===============================
    # Slice selection (3D only)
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

            data = cube[il_idx, :, :]   # (XL, T)
            x_vals = crosslines
            y_vals = times

            x_label = "Crossline"
            y_label = "Time (ms)"
            title = f"Inline {selected_inline}"

        elif slice_type == "Crossline":

            selected_crossline = st.select_slider(
                "Crossline",
                options=crosslines.tolist(),
                value=crosslines[len(crosslines)//2],
                key=f"{key_prefix}_crossline"
            )

            xl_idx = np.where(crosslines == selected_crossline)[0][0]

            data = cube[:, xl_idx, :]   # (IL, T)
            x_vals = inlines
            y_vals = times

            x_label = "Inline"
            y_label = "Time (ms)"
            title = f"Crossline {selected_crossline}"

        else:

            selected_time = st.slider(
                "Time (ms)",
                float(times.min()),
                float(times.max()),
                float(times[len(times)//2]),
                key=f"{key_prefix}_time"
            )

            t_idx = int(np.argmin(np.abs(times - selected_time)))

            data = cube[:, :, t_idx]   # (IL, XL)
            x_vals = inlines
            y_vals = crosslines

            x_label = "Inline"
            y_label = "Crossline"
            title = f"Time Slice {selected_time:.1f} ms"

    # ===============================
    # Amplitude scaling
    # ===============================
    vm = np.percentile(data, 99)
    zmin, zmax = -vm, vm

    # ===============================
    # 🔥 IMPORTANT: ORIENTATION FIX
    # ===============================
    fig = go.Figure(go.Heatmap(
        z=data.T,   # transpose supaya y vertical = time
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
        height=650
    )

    # time downward
    fig.update_yaxes(autorange="reversed")

    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")
    



def interactive_2d_viewer_rgb_old(cube, header=None, key_prefix="viewer2d"):

    header = header or {}

    if cube.ndim != 4:
        st.error("RGB viewer expects 4D cube (IL, XL, T, 3)")
        return

    # ===============================
    # 🔥 USE STANDARD AXIS BUILDER
    # ===============================
    from .viewer import build_axes
    inlines, xlines, times = build_axes(header, cube.shape[:3])

    n_il, n_xl, n_t, _ = cube.shape

    slice_type = st.radio(
        "Slice Type",
        ["Inline", "Crossline", "Time Slice"],
        index=2,
        horizontal=True,
        key=f"{key_prefix}_slice"
    )

    # =========================================================
    # INLINE (IL FIXED → XL vs TIME)
    # =========================================================
    if slice_type == "Inline":

        il_val = st.select_slider(
            "Inline",
            options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key=f"{key_prefix}_il"
        )

        il_idx = int(np.argmin(np.abs(inlines - il_val)))

        img = cube[il_idx, :, :, :]   # (XL, T, 3)
        img = np.transpose(img, (1, 0, 2))  # 👉 (T, XL, 3)

        x_vals = xlines
        y_vals = times

        x_label = "Crossline"
        y_label = "Time (ms)"
        title = f"Inline {il_val}"

    # =========================================================
    # CROSSLINE (XL FIXED → IL vs TIME)
    # =========================================================
    elif slice_type == "Crossline":

        xl_val = st.select_slider(
            "Crossline",
            options=xlines.tolist(),
            value=xlines[len(xlines)//2],
            key=f"{key_prefix}_xl"
        )

        xl_idx = int(np.argmin(np.abs(xlines - xl_val)))

        img = cube[:, xl_idx, :, :]   # (IL, T, 3)
        img = np.transpose(img, (1, 0, 2))  # 👉 (T, IL, 3)

        x_vals = inlines
        y_vals = times

        x_label = "Inline"
        y_label = "Time (ms)"
        title = f"Crossline {xl_val}"

    # =========================================================
    # TIME SLICE (TIME FIXED → IL vs XL)
    # =========================================================
    else:

        t_val = st.select_slider(
            "Time",
            options=times.tolist(),
            value=times[len(times)//2],
            key=f"{key_prefix}_t"
        )

        t_idx = int(np.argmin(np.abs(times - t_val)))

        img = cube[:, :, t_idx, :]   # (IL, XL, 3)
        img = np.transpose(img, (1, 0, 2))  # 👉 (XL, IL, 3)

        x_vals = inlines
        y_vals = xlines

        x_label = "Inline"
        y_label = "Crossline"
        title = f"Time {t_val:.1f} ms"

    # =========================================================
    # NORMALIZE RGB
    # =========================================================
    img = np.clip(img, 0, 1)
    img = (img * 255).astype(np.uint8)


    # =========================================================
    # 🔥 PLOT (NO go.Image → FULL CONTROL AXIS)
    fig = go.Figure(go.Image(
        z=img,
        x0=x_vals[0],
        dx=(x_vals[-1] - x_vals[0]) / max(len(x_vals)-1, 1),
        y0=y_vals[0],
        dy=(y_vals[-1] - y_vals[0]) / max(len(y_vals)-1, 1)
    ))

    # =========================================================
    # AXIS FIX
    # =========================================================
    fig.update_layout(
        title=title,
        height=650,
        xaxis_title=x_label,
        yaxis_title=y_label
    )

    fig.update_yaxes(autorange="reversed")

    # aspect ratio konsisten
    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")

def interactive_2d_viewer_rgb(cube, header=None, key_prefix="viewer2d"):

    header = header or {}

    if cube.ndim != 4:
        st.error("RGB viewer expects 4D cube (IL, XL, T, 3)")
        return

    from .viewer import build_axes
    inlines, xlines, times = build_axes(header, cube.shape[:3])

    slice_type = st.radio(
        "Slice Type",
        ["Inline", "Crossline", "Time Slice"],
        index=2,
        horizontal=True,
        key=f"{key_prefix}_slice"
    )

    # ===============================
    # SLICE LOGIC (UNCHANGED)
    # ===============================
    if slice_type == "Inline":
        il_val = st.select_slider("Inline", options=inlines.tolist(),
                                 value=inlines[len(inlines)//2],
                                 key=f"{key_prefix}_il")

        il_idx = int(np.argmin(np.abs(inlines - il_val)))
        img = cube[il_idx, :, :, :]
        img = np.transpose(img, (1, 0, 2))  # (T, XL, 3)

        x_vals = xlines
        y_vals = times

        x_label = "Crossline"
        y_label = "Time (ms)"
        title = f"Inline {il_val}"

    elif slice_type == "Crossline":
        xl_val = st.select_slider("Crossline", options=xlines.tolist(),
                                 value=xlines[len(xlines)//2],
                                 key=f"{key_prefix}_xl")

        xl_idx = int(np.argmin(np.abs(xlines - xl_val)))
        img = cube[:, xl_idx, :, :]
        img = np.transpose(img, (1, 0, 2))  # (T, IL, 3)

        x_vals = inlines
        y_vals = times

        x_label = "Inline"
        y_label = "Time (ms)"
        title = f"Crossline {xl_val}"

    else:
        t_val = st.select_slider("Time", options=times.tolist(),
                                value=times[len(times)//2],
                                key=f"{key_prefix}_t")

        t_idx = int(np.argmin(np.abs(times - t_val)))
        img = cube[:, :, t_idx, :]
        img = np.transpose(img, (1, 0, 2))  # (XL, IL, 3)

        x_vals = inlines
        y_vals = xlines

        x_label = "Inline"
        y_label = "Crossline"
        title = f"Time {t_val:.1f} ms"

    # ===============================
    # 🔥 DYNAMIC NORMALIZATION (KEEP YOUR IMPROVEMENT)
    # ===============================
    # img = np.nan_to_num(img)

    # for i in range(3):
    #     ch = img[..., i]
    #     scale = np.percentile(ch, 99)
    #     img[..., i] = ch / (scale + 1e-8)

    # img = np.clip(img, 0, 1)
    # img = (img * 255).astype(np.uint8)

    img = np.nan_to_num(img)

    p1, p99 = np.percentile(img, [1, 99])
    img = (img - p1) / (p99 - p1 + 1e-8)

    img = np.clip(img, 0, 1)
    img = (img * 255).astype(np.uint8)

    # ===============================
    # 🔥 CRITICAL FIX: PROPER AXIS MAPPING
    # ===============================
    fig = go.Figure(go.Image(
        z=img,
        x0=x_vals[0],
        dx=(x_vals[-1] - x_vals[0]) / max(len(x_vals)-1, 1),
        y0=y_vals[0],
        dy=(y_vals[-1] - y_vals[0]) / max(len(y_vals)-1, 1),
        zsmooth="fast"
    ))

    # ===============================
    # AXIS + GEO CONSISTENCY
    # ===============================
    fig.update_layout(
        title=title,
        height=650,
        xaxis_title=x_label,
        yaxis_title=y_label
    )

    fig.update_yaxes(autorange="reversed")

    # 🔥 KEEP GEOMETRY CORRECT
    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")

def show_seismic_gray(
    cube,
    header=None,
    key_prefix="single_gray",
    color="gray"   # 🔥 NEW PARAMETER
):
    import streamlit as st
    import numpy as np
    import plotly.graph_objects as go

    if cube.ndim != 3:
        st.error("Cube must be 3D (IL, XL, T)")
        return

    inlines, xlines, times = build_axes(header, cube.shape)

    # ==========================
    # SLICE SELECTOR
    # ==========================
    slice_type = st.radio(
        "Slice Type",
        ["Inline", "Crossline", "Time Slice"],
        index=2,
        horizontal=True,
        key=f"{key_prefix}_slice_type"
    )

    # ==========================
    # INLINE
    # ==========================
    if slice_type == "Inline":

        il_val = st.select_slider(
            "Inline",
            options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key=f"{key_prefix}_il"
        )

        il_idx = int(np.argmin(np.abs(inlines - il_val)))

        img = cube[il_idx, :, :].T
        x_axis = xlines
        y_axis = times
        title = f"Inline {il_val}"

    # ==========================
    # CROSSLINE
    # ==========================
    elif slice_type == "Crossline":

        xl_val = st.select_slider(
            "Crossline",
            options=xlines.tolist(),
            value=xlines[len(xlines)//2],
            key=f"{key_prefix}_xl"
        )

        xl_idx = int(np.argmin(np.abs(xlines - xl_val)))

        img = cube[:, xl_idx, :].T
        x_axis = inlines
        y_axis = times
        title = f"Crossline {xl_val}"

    # ==========================
    # TIME SLICE
    # ==========================
    else:

        t_val = st.select_slider(
            "Time",
            options=times.tolist(),
            value=times[len(times)//2],
            key=f"{key_prefix}_t"
        )

        t_idx = int(np.argmin(np.abs(times - t_val)))

        img = cube[:, :, t_idx].T
        x_axis = inlines
        y_axis = xlines
        title = f"Time {t_val:.1f}"

    # ==========================
    # NORMALIZATION (SAFE)
    # ==========================
    img = np.nan_to_num(img)

    scale = np.percentile(np.abs(img), 99)
    img = img / (scale + 1e-8)

    img = np.tanh(img)  # gentle compression

    # ==========================
    # COLOR HANDLING
    # ==========================
    if color == "gray":
        z = img
        colorscale = "Greys"

    elif color == "red":
        z = img
        colorscale = "Reds"

    elif color == "green":
        z = img
        colorscale = "Greens"

    elif color == "blue":
        z = img
        colorscale = "Blues"

    else:
        z = img
        colorscale = "Greys"

    # ==========================
    # PLOT
    # ==========================
    fig = go.Figure(go.Heatmap(
        z=z,
        x=x_axis,
        y=y_axis,
        colorscale=colorscale,
        zsmooth=False
    ))

    fig.update_yaxes(autorange="reversed")

    fig.update_layout(
        title=title,
        height=800,
        margin=dict(l=10, r=10, t=40, b=10)
    )

    fig.update_xaxes(title="X Axis (Geometric)")
    fig.update_yaxes(title="Y Axis (Geometric)")

    aspect_ratio = len(x_axis) / len(y_axis)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)
    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_{color}")

def interactive_single_channel_rgb(
    cube,
    color="red",
    header=None,
    key_prefix="single_rgb"
):

    if cube.ndim != 3:
        st.error("Cube must be 3D")
        return

    inlines, xlines, times = build_axes(header, cube.shape)
    slice_type = st.radio(
        "Slice Type",
        ["Inline", "Crossline", "Time Slice"],
        index=2,
        horizontal=True,
        key=f"{key_prefix}_slice_type"
    )

    # =========================================================
    # INLINE
    # =========================================================
    if slice_type == "Inline":

        il_val = st.select_slider(
            "Inline",
            options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key=f"{key_prefix}_il"
        )

        il_idx = int(np.argmin(np.abs(inlines - il_val)))

        img = cube[il_idx, :, :]   # (XL, T)
        img = img.T                # 👉 (T, XL)

        x_axis = xlines
        y_axis = times
        title = f"Inline {il_val}"

    # =========================================================
    # CROSSLINE
    # =========================================================
    elif slice_type == "Crossline":

        xl_val = st.select_slider(
            "Crossline",
            options=xlines.tolist(),
            value=xlines[len(xlines)//2],
            key=f"{key_prefix}_xl"
        )

        xl_idx = int(np.argmin(np.abs(xlines - xl_val)))

        img = cube[:, xl_idx, :]   # (IL, T)
        img = img.T                # 👉 (T, IL)

        x_axis = inlines
        y_axis = times
        title = f"Crossline {xl_val}"

    # =========================================================
    # TIME
    # =========================================================
    else:

        t_val = st.select_slider(
            "Time",
            options=times.tolist(),
            value=times[len(times)//2],
            key=f"{key_prefix}_t"
        )

        t_idx = int(np.argmin(np.abs(times - t_val)))

        img = cube[:, :, t_idx]   # (IL, XL)
        img = img.T               # 👉 (XL, IL)

        x_axis = inlines
        y_axis = xlines
        title = f"Time {t_val}"

    # =========================================================
    # RGB channel map (TETAP ADA)
    # =========================================================
    img = np.clip(img, 0, 1)

    rgb = np.zeros((*img.shape, 3))

    if color == "red":
        rgb[..., 0] = img
        colorscale = "Reds"
    elif color == "green":
        rgb[..., 1] = img
        colorscale = "Greens"
    else:
        rgb[..., 2] = img
        colorscale = "Blues"

    # =========================================================
    # PLOT (FIX ORIENTATION)
    # =========================================================
    fig = go.Figure(go.Heatmap(
        z=img,                 # ❗ NO .T di sini
        x=x_axis,
        y=y_axis,
        zsmooth="best",
        colorscale=colorscale
    ))

    fig.update_yaxes(autorange="reversed")

    fig.update_layout(
        title=title,
        height=800,
        margin=dict(l=10, r=10, t=40, b=10)
    )

    # =========================================================
    # AXIS LABEL
    # =========================================================
    fig.update_xaxes(title="X Axis (Geometric)")
    fig.update_yaxes(title="Y Axis (Geometric)")
    aspect_ratio = len(x_axis) / len(y_axis)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)
    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")
    
    
    
def show_spectrogram_panel(spec_cube, freqs, header=None, key_prefix="spec_panel"):

    if spec_cube is None or spec_cube.ndim != 4:
        st.warning("Spectral panel requires 4D cube (IL, XL, Time, Freq)")
        return

    header = header or {}

    n_il, n_xl, n_t, n_f = spec_cube.shape

    # =========================
    # AXIS
    # =========================
    inlines = np.asarray(header.get("inlines", np.arange(n_il)))
    xlines = np.asarray(header.get("crosslines", np.arange(n_xl)))
    
    hop = header.get("spectral_hop", 3)
    dt = header.get("sample_interval_ms", 1)
    times = np.arange(n_t) * hop * dt

    freqs = np.asarray(freqs)

    # =========================
    # SELECT LOCATION (REAL VALUE)
    # =========================
    il_val = st.select_slider(
        "Inline",
        options=inlines.tolist(),
        value=inlines[len(inlines)//2],
        key=f"{key_prefix}_il"
    )

    xl_val = st.select_slider(
        "Crossline",
        options=xlines.tolist(),
        value=xlines[len(xlines)//2],
        key=f"{key_prefix}_xl"
    )

    # convert to index
    il_idx = int(np.argmin(np.abs(inlines - il_val)))
    xl_idx = int(np.argmin(np.abs(xlines - xl_val)))

    # =========================
    # GET SPECTROGRAM
    # =========================
    spec_panel = spec_cube[il_idx, xl_idx, :, :]  # (time, freq)

    z = spec_panel

    # =========================
    # SCALING (LOG BETTER)
    # =========================
    z = np.log1p(z)

    vmin = np.percentile(z, 5)
    vmax = np.percentile(z, 99)

    # =========================
    # PLOT
    # =========================
    fig = go.Figure(go.Heatmap(
        z=z,
        x=freqs,
        y=times,
        colorscale="Turbo",
        zmin=vmin,
        zmax=vmax,
        zsmooth="best",  # 🔥 INI KUNCI
        colorbar=dict(title="Amplitude")
    ))

    fig.update_layout(
        title=f"Spectrogram | IL={il_val} XL={xl_val}",
        xaxis_title="Frequency (Hz)",
        yaxis_title="Times (ms, spectral)",
        height=650
    )

    # seismic style (time downward)
    fig.update_yaxes(autorange="reversed")

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")

    # =========================
    # DEBUG
    # =========================
    with st.expander("DEBUG Spectrogram"):
        st.write("spec_panel shape:", spec_panel.shape)
        st.write("IL index:", il_idx, "| XL index:", xl_idx)


def interactive_3d_spectral(cube, header=None, key_prefix="spec3d"):

    if cube is None or cube.ndim != 3:
        st.error("Spectral 3D viewer requires 3D cube")
        return

    n_il, n_xl, n_t = cube.shape

    # ===============================
    # AXIS
    # ===============================
    from .viewer import build_axes
    inlines, crosslines, times = build_axes(header or {}, cube.shape)

    # ===============================
    # CONTROLS
    # ===============================
    col1, col2, col3 = st.columns(3)

    with col1:
        il_val = st.select_slider("Inline", options=inlines.tolist(),
                                 value=inlines[len(inlines)//2],
                                 key=f"{key_prefix}_il")
        il = np.argmin(np.abs(inlines - il_val))

    with col2:
        xl_val = st.select_slider("Crossline", options=crosslines.tolist(),
                                 value=crosslines[len(crosslines)//2],
                                 key=f"{key_prefix}_xl")
        xl = np.argmin(np.abs(crosslines - xl_val))

    with col3:
        t_val = st.slider("Time",
                          float(times.min()),
                          float(times.max()),
                          float(times[len(times)//2]),
                          key=f"{key_prefix}_t")
        t = np.argmin(np.abs(times - t_val))

    # ===============================
    # DISPLAY TOGGLE
    # ===============================
    c1, c2, c3 = st.columns(3)

    show_il = c1.checkbox("Inline", True, key=f"{key_prefix}_show_il")
    show_xl = c2.checkbox("Crossline", True, key=f"{key_prefix}_show_xl")
    show_t  = c3.checkbox("Time Slice", True, key=f"{key_prefix}_show_t")

    # ===============================
    # DATA
    # ===============================
    inline_slice = cube[il, :, :]
    crossline_slice = cube[:, xl, :]
    time_slice = cube[:, :, t]

    vm = np.percentile(np.abs(cube), 99)

    fig = go.Figure()

    # ===============================
    # INLINE
    # ===============================
    if show_il:
        X = np.tile(crosslines, (n_t, 1))
        Y = np.full((n_t, n_xl), inlines[il])
        Z = np.tile(times[:, None], (1, n_xl))

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=inline_slice.T,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            showscale=False,
            name="Inline"
        ))

    # ===============================
    # CROSSLINE
    # ===============================
    if show_xl:
        X = np.full((n_t, n_il), crosslines[xl])
        Y = np.tile(inlines, (n_t, 1))
        Z = np.tile(times[:, None], (1, n_il))

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=crossline_slice.T,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            showscale=False,
            name="Crossline"
        ))

    # ===============================
    # TIME SLICE
    # ===============================
    if show_t:
        X = np.tile(crosslines, (n_il, 1))
        Y = np.tile(inlines[:, None], (1, n_xl))
        Z = np.full((n_il, n_xl), times[t])

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=time_slice,
            colorscale="RdBu",
            cmin=-vm, cmax=vm,
            colorbar=dict(title="Amplitude"),
            name="Time"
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

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")


def rgb_to_plotly(img):
    """
    Convert RGB image (H,W,3) → colorscale + surfacecolor
    """
    h, w, _ = img.shape

    # flatten
    flat_img = img.reshape(-1, 3)

    # index
    idx = np.arange(len(flat_img))

    # colorscale
    colorscale = [
        [i / (len(flat_img) - 1), f'rgb({int(r*255)},{int(g*255)},{int(b*255)})']
        for i, (r, g, b) in enumerate(flat_img)
    ]

    surfacecolor = idx.reshape(h, w)

    return surfacecolor, colorscale

def interactive_3d_rgb(cube, header=None, key_prefix="rgb3d"):

    import numpy as np
    import plotly.graph_objects as go
    import streamlit as st

    if cube is None or cube.ndim != 4:
        st.error("RGB 3D viewer requires 4D cube (IL, XL, T, 3)")
        return

    n_il, n_xl, n_t, _ = cube.shape

    from .viewer import build_axes
    inlines, crosslines, times = build_axes(header or {}, cube.shape[:3])

    # ===============================
    # CONTROLS
    # ===============================
    col1, col2, col3 = st.columns(3)

    with col1:
        il_val = st.select_slider("Inline", options=inlines.tolist(),
                                 value=inlines[len(inlines)//2],
                                 key=f"{key_prefix}_il")
        il = np.argmin(np.abs(inlines - il_val))

    with col2:
        xl_val = st.select_slider("Crossline", options=crosslines.tolist(),
                                 value=crosslines[len(crosslines)//2],
                                 key=f"{key_prefix}_xl")
        xl = np.argmin(np.abs(crosslines - xl_val))

    with col3:
        t_val = st.select_slider("Time", options=times.tolist(),
                                value=times[len(times)//2],
                                key=f"{key_prefix}_t")
        t = np.argmin(np.abs(times - t_val))

    # ===============================
    # DISPLAY TOGGLE
    # ===============================
    c1, c2, c3 = st.columns(3)

    show_il = c1.checkbox("Inline", True, key=f"{key_prefix}_show_il")
    show_xl = c2.checkbox("Crossline", True, key=f"{key_prefix}_show_xl")
    show_t  = c3.checkbox("Time Slice", True, key=f"{key_prefix}_show_t")


    fig = go.Figure()

    # ===============================
    # RGB → PSEUDO INTENSITY
    # ===============================
    def rgb_to_scalar(img):
        r = img[..., 0]
        g = img[..., 1]
        b = img[..., 2]

        # 🔥 weighted + contrast boost
        scalar = 0.6*r + 0.3*g + 0.1*b

        # normalize
        p1, p99 = np.percentile(scalar, [1, 99])
        scalar = np.clip((scalar - p1) / (p99 - p1 + 1e-8), 0, 1)

        return scalar

    # ===============================
    # INLINE
    # ===============================
    if show_il:
        img = cube[il, :, :, :]
        img = np.transpose(img, (1, 0, 2))
        scalar = rgb_to_scalar(img)

        X = np.tile(crosslines, (n_t, 1))
        Y = np.full((n_t, n_xl), inlines[il])
        Z = np.tile(times[:, None], (1, n_xl))

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=scalar,
            colorscale="Turbo",   # 🔥 lebih "RGB feel"
            showscale=False,
            name="Inline"
        ))

    # ===============================
    # CROSSLINE
    # ===============================
    if show_xl:
        img = cube[:, xl, :, :]
        img = np.transpose(img, (1, 0, 2))
        scalar = rgb_to_scalar(img)

        X = np.full((n_t, n_il), crosslines[xl])
        Y = np.tile(inlines, (n_t, 1))
        Z = np.tile(times[:, None], (1, n_il))

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=scalar,
            colorscale="Turbo",
            showscale=False,
            name="Crossline"
        ))

    # ===============================
    # TIME
    # ===============================
    if show_t:
        img = cube[:, :, t, :]
        scalar = rgb_to_scalar(img)

        X = np.tile(crosslines, (n_il, 1))
        Y = np.tile(inlines[:, None], (1, n_xl))
        Z = np.full((n_il, n_xl), times[t])

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=scalar,
            colorscale="Turbo",
            colorbar=dict(title="RGB Blend"),
            name="Time"
        ))

    # ===============================
    # LAYOUT
    # ===============================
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
                z=1.5
            ),

            camera=dict(
                eye=dict(x=1.6, y=1.6, z=1.2)
            ),
        ),
        margin=dict(l=0, r=0, b=0, t=40)
    )

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")
