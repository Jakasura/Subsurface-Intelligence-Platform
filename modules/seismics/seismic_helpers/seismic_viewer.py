import streamlit as st
import numpy as np
import plotly.graph_objects as go

# =====================================================
# 2D INTERACTIVE VIEWER NEW (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_2d_viewer(cube, header=None, key_prefix="viewer2d", show_seismic_colorbar = True, gain=1.0):
    # ===============================
    # Default visualization settings
    # ===============================
    center_zero = True
    colorscale = "rdbu"
    show_seismic_colorbar = True

    # ===============================
    # Detect 2D or 3D
    # ===============================
    if cube.ndim == 2:
        n_tr, n_t = cube.shape

        x_vals = np.arange(n_tr)
        y_vals = np.arange(n_t)

        data = cube
        is_2d = True

        title = "2D Line"
        x_label = "Trace Number"
        y_label = "Sample / Time"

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

        center_zero = st.toggle(
            "Center Zero (Seismic Mode)",
            value=True,
            key=f"{key_prefix}_center_zero"
        )
        show_seismic_colorbar = st.toggle(
            "Show Seismic Legend",
            value=True,
            key=f"{key_prefix}_show_seismic_legend"
        )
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
        cola, colb = st.columns(2)
        with cola:
            center_zero = st.toggle("Center Zero (Seismic Mode)", value=True, key=f"{key_prefix}_center_zero")
        with colb:
            show_seismic_colorbar = st.toggle(
                "Show Seismic Legend",
                value=True,
                key=f"{key_prefix}_show_seismic_legend"
            )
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
        showscale=show_seismic_colorbar,
        colorbar=dict(
            title="Amplitude",
            x=1.01,
            y=0.30,
            len=0.40,
            thickness=15
        )
    ))

    fig.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title=y_label,
        height=650,
        margin=dict(
            l=40,
            r=90,
            t=60,
            b=40
        )
    )

    # time downward
    fig.update_yaxes(autorange="reversed")

    # ==========================================
    # 2D HORIZON OVERLAY
    # ==========================================

    horizons_2d = st.session_state.get(
        "horizon_2d_data",
        {}
    )

    visible_2d = st.session_state.get(
        "visible_horizons_2d",
        list(horizons_2d.keys())
    )

    for hz_name in visible_2d:

        if hz_name not in horizons_2d:
            continue

        hz_info = horizons_2d[hz_name]

        df = hz_info["data"]
        color = hz_info["color"]

        if not all(
            c in df.columns
            for c in [
                "INLINE",
                "CROSSLINE",
                "TWT_MS"
            ]
        ):
            continue

        # =====================================
        # CASE A
        # REAL 2D SEISMIC LINE
        # =====================================
        if is_2d:

            h = df.copy()

            if h["INLINE"].nunique() <= 1:

                h = h.sort_values(
                    "CROSSLINE"
                )

                x_plot = np.arange(len(h))

            elif h["CROSSLINE"].nunique() <= 1:

                h = h.sort_values(
                    "INLINE"
                )

                x_plot = np.arange(len(h))

            else:
                continue

            fig.add_trace(
                go.Scatter(
                    x=x_plot,
                    y=h["TWT_MS"],
                    mode="lines",
                    name=hz_name,
                    line=dict(
                        color=color,
                        width=3
                    )
                )
            )

        # =====================================
        # CASE B
        # 3D CUBE -> INLINE VIEW
        # =====================================
        elif slice_type == "Inline":

            if df["INLINE"].nunique() != 1:
                continue

            hz_inline = df["INLINE"].iloc[0]

            if hz_inline != selected_inline:
                continue

            h = df.sort_values(
                "CROSSLINE"
            )

            fig.add_trace(
                go.Scatter(
                    x=h["CROSSLINE"],
                    y=h["TWT_MS"],
                    mode="lines",
                    name=hz_name,
                    line=dict(
                        color=color,
                        width=3
                    )
                )
            )

        # =====================================
        # CASE C
        # 3D CUBE -> CROSSLINE VIEW
        # =====================================
        elif slice_type == "Crossline":

            if df["CROSSLINE"].nunique() != 1:
                continue

            hz_crossline = df["CROSSLINE"].iloc[0]

            if hz_crossline != selected_crossline:
                continue

            h = df.sort_values(
                "INLINE"
            )

            fig.add_trace(
                go.Scatter(
                    x=h["INLINE"],
                    y=h["TWT_MS"],
                    mode="lines",
                    name=hz_name,
                    line=dict(
                        color=color,
                        width=3
                    )
                )
            )

        # =====================================
        # CASE D
        # TIMESLICE
        # =====================================
        elif slice_type == "Time Slice":

            continue

    # ==================================================
    # HORIZON OVERLAY
    # ==================================================
    if cube.ndim == 3:
        horizons = st.session_state.get(
            "horizon_3d_data",
            {}
        )
        visible = st.session_state.get(
            "visible_horizons_3d",
            list(horizons.keys())
        )

        for hz_name in visible:

            if hz_name not in horizons:
                continue

            hz_info = horizons[hz_name]

            df = hz_info["data"]
            dimension = hz_info.get(
                "dimension",
                "2D"
            )
            color = hz_info["color"]

            if not all(
                c in df.columns
                for c in [
                    "INLINE",
                    "CROSSLINE",
                    "TWT_MS"
                ]
            ):
                continue

            # -------------------------
            # INLINE VIEW
            # -------------------------
            if (not is_2d
                and slice_type == "Inline"
            ):

                h = df[df["INLINE"] == selected_inline]
                if h.empty:
                    continue

                h = h.sort_values("CROSSLINE")

                fig.add_trace(
                    go.Scatter(
                        x=h["CROSSLINE"],
                        y=h["TWT_MS"],
                        mode="lines",
                        name=hz_name,
                        line=dict(
                            color=color,
                            width=3
                        )
                    )
                )

            # -------------------------
            # CROSSLINE VIEW
            # -------------------------
            elif (not is_2d
                and slice_type == "Crossline"
            ):
                h = df[df["CROSSLINE"] == selected_crossline]
                if h.empty:
                    continue

                h = h.sort_values("INLINE")
                fig.add_trace(
                    go.Scatter(
                        x=h["INLINE"],
                        y=h["TWT_MS"],
                        mode="lines",
                        name=hz_name,
                        line=dict(
                            color=color,
                            width=3
                        )
                    )
                )

            # -------------------------
            # TIME SLICE VIEW
            # -------------------------
            elif (not is_2d
                and slice_type == "Time Slice"
            ):
                tol = 4
                h = df[
                    np.abs(
                        df["TWT_MS"]
                        - selected_time
                    )
                    <= tol
                ]

                if h.empty:
                    continue

                fig.add_trace(
                    go.Scatter(
                        x=h["INLINE"],
                        y=h["CROSSLINE"],
                        mode="markers",
                        marker=dict(
                            size=5,
                            color=color
                        ),
                        name=hz_name
                    )
                )

    # untuk 2D line, jangan paksa aspect ratio
    aspect_ratio = len(x_vals) / len(y_vals)
    fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    if not is_2d:
        aspect_ratio = len(x_vals) / len(y_vals)
        fig.update_yaxes(scaleanchor="x", scaleratio=1/aspect_ratio)

    # ==========================================
    # SMART LEGEND MANAGEMENT
    # ==========================================

    has_horizon = False

    # 2D horizon
    if len(visible_2d) > 0:
        has_horizon = True

    # 3D horizon
    if cube.ndim == 3:
        if len(visible) > 0:
            has_horizon = True

    # ------------------------------------------
    # CASE 1
    # Horizon + Seismic Legend
    # ------------------------------------------
    if has_horizon and show_seismic_colorbar:

        fig.update_layout(
            legend=dict(
                title="Horizons",
                x=1.02,
                y=1.00,
                xanchor="left",
                yanchor="top",
                bgcolor="rgba(0,0,0,0)"
            )
        )

        if len(fig.data) > 0 and isinstance(fig.data[0], go.Heatmap):
            fig.data[0].colorbar.update(
                x=1.01,
                y=0.32,
                len=0.35
            )

    # ------------------------------------------
    # CASE 2
    # Horizon Only
    # ------------------------------------------
    elif has_horizon and not show_seismic_colorbar:

        fig.update_layout(
            legend=dict(
                title="Horizons",
                x=1.02,
                y=1.00,
                xanchor="left",
                yanchor="top",
                bgcolor="rgba(0,0,0,0)"
            )
        )

    # ------------------------------------------
    # CASE 3
    # Seismic Only
    # ------------------------------------------
    elif (not has_horizon) and show_seismic_colorbar:

        if len(fig.data) > 0 and isinstance(fig.data[0], go.Heatmap):
            fig.data[0].colorbar.update(
                x=1.02,
                y=0.50,
                len=0.85
            )

        fig.update_layout(
            showlegend=False
        )

    # ------------------------------------------
    # CASE 4
    # No Horizon + No Seismic Legend
    # ------------------------------------------
    else:

        fig.update_layout(
            showlegend=False
        )

    st.plotly_chart(fig, use_container_width=True, key=f"{key_prefix}_plot")


# =====================================================
# 3D INTERACTIVE VIEWER (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_3d_viewer(cube, header=None, key_prefix="viewer3d", gain=1.0):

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
    col1, col2, col3, col4, col5= st.columns(5)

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
    with col5:
        seismic_opacity = st.slider(
            "Seismic Opacity",
            min_value=0.1,
            max_value=1.0,
            value=0.85,
            step=0.05,
            key=f"{key_prefix}_seis_opacity"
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
        "Colorscale Seismic",
        list(colorscale_map.keys()),
        index=0,
        key=f"{key_prefix}_colorscale"
    )
    show_seismic_colorbar = st.toggle(
        "Show Seismic Legend",
        value=True,
        key=f"{key_prefix}_seis_legend"
    )

    colorscale = colorscale_map[colorscale_ui]
    center_zero = st.toggle("Center Zero (Seismic Mode)", value=True, key=f"{key_prefix}_center_zero")

    horizon_colorscale_map = {
        "Turbo": "turbo",
        "Viridis": "viridis",
        "Plasma": "plasma",
        "Inferno": "inferno",
        "Cividis": "cividis",
        "Jet": "jet",
        "Rainbow": "rainbow"
    }

    visible_horizon_check = [
        h
        for h in st.session_state.get(
            "visible_horizons_3d_3dviewer",
            []
        )
        if h in st.session_state.get(
            "horizon_3d_data",
            {}
        )
    ]

    has_horizon = len(visible_horizon_check) > 0
    show_horizon_surface = False
    show_horizon_colorbar = False

    horizon_cfg = {

        "cmap": "turbo",
        "auto": True,
        "show_colorbar": False,
        "opacity": 0.75,
        "enabled": has_horizon,
        "visible": False

    }

    if has_horizon:

        with st.expander(
            "🎨 Horizon Settings",
            expanded=False
        ):

            horizon_colormap_ui = st.selectbox(
                "Horizon Colormap",
                list(horizon_colorscale_map.keys()),
                index=0,
                key=f"{key_prefix}_hz_cmap"
            )

            horizon_auto_range = st.toggle(
                "Auto Range",
                value=True,
                key=f"{key_prefix}_hz_auto"
            )

            show_horizon_colorbar = st.toggle(
                "Show Horizon Legend",
                value=True,
                key=f"{key_prefix}_hz_legend"
            )

            horizon_opacity = st.slider(
                "Horizon Opacity",
                min_value=0.1,
                max_value=1.0,
                value=0.75,
                step=0.05,
                key=f"{key_prefix}_hz_opacity"
            )

            if not horizon_auto_range:

                c1, c2 = st.columns(2)

                with c1:
                    horizon_min = st.number_input(
                        "Min TWT",
                        value=1000.0,
                        key=f"{key_prefix}_hz_min"
                    )

                with c2:
                    horizon_max = st.number_input(
                        "Max TWT",
                        value=3000.0,
                        key=f"{key_prefix}_hz_max"
                    )

            horizon_cfg = {
                "cmap": horizon_colorscale_map[horizon_colormap_ui],
                "auto": horizon_auto_range,
                "show_colorbar": show_horizon_colorbar,
                "opacity": horizon_opacity,
                "enabled": True,
            }

    # ======================================================
    # Display Options
    # ======================================================
    st.markdown("### Display Planes")

    c1, c2, c3, c4= st.columns(4)

    with c1:
        show_inline = st.checkbox("Show Inline", value=True, key=f"{key_prefix}_show_il")

    with c2:
        show_crossline = st.checkbox("Show Crossline", value=True, key=f"{key_prefix}_show_xl")

    with c3:
        show_time = st.checkbox("Show Time Slice", value=True, key=f"{key_prefix}_show_t")
    if has_horizon:
        with c4:
            show_horizon_surface = st.checkbox(
                "Show Horizon",
                value=False,
                key=f"{key_prefix}_show_horizon"
            )
    else:
        show_horizon_surface = False

    show_seismic_inline_cb = (
        show_seismic_colorbar
        and show_inline
    )

    show_seismic_xline_cb = (
        show_seismic_colorbar
        and (not show_inline)
        and show_crossline
    )

    show_seismic_time_cb = (
        show_seismic_colorbar
        and (not show_inline)
        and (not show_crossline)
        and show_time
    )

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

    # ==================================================
    # SMART COLORBAR LAYOUT
    # ==================================================

    seismic_colorbar = None
    horizon_colorbar = None

    if show_seismic_colorbar:
        seismic_colorbar = dict(
            title="Amplitude",
            x=1.03,
            y=0.78,
            len=0.40,
            thickness=18
        )

    if has_horizon and show_horizon_colorbar:
        horizon_colorbar = dict(
            title="Horizon TWT (ms)",
            x=1.03,
            y=0.25,
            len=0.40,
            thickness=18
        )

    # hanya seismic
    if (
        show_seismic_colorbar
        and not show_horizon_colorbar
    ):

        seismic_colorbar["y"] = 0.50
        seismic_colorbar["len"] = 0.85

    # hanya horizon
    if (
        show_horizon_colorbar
        and not show_seismic_colorbar
    ):

        horizon_colorbar["y"] = 0.50
        horizon_colorbar["len"] = 0.85

    fig = go.Figure()

    seismic_colorbar_added = False
    horizon_colorbar_added = False

    # ======================================================
    # INLINE PLANE
    # ======================================================
    if show_inline:

        X_il = np.tile(crosslines, (n_t, 1))
        Y_il = np.full((n_t, n_xl), inlines[il])
        Z_il = np.tile(times[:, None], (1, n_xl))

        fig.add_trace(
            go.Surface(
                x=X_il,
                y=Y_il,
                z=Z_il,
                surfacecolor=inline_slice.T * gain,
                colorscale=colorscale,
                cmin=cmin,
                cmax=cmax,
                showscale=show_seismic_inline_cb,
                colorbar=seismic_colorbar,
                opacity=seismic_opacity,
                name="Inline"
            )
        )
        seismic_colorbar_added = True

    # ======================================================
    # CROSSLINE PLANE
    # ======================================================
    if show_crossline:

        X_xl = np.full((n_t, n_il), crosslines[xl])
        Y_xl = np.tile(inlines, (n_t, 1))
        Z_xl = np.tile(times[:, None], (1, n_il))

        fig.add_trace(
            go.Surface(
                x=X_xl,
                y=Y_xl,
                z=Z_xl,
                surfacecolor=crossline_slice.T * gain,
                colorscale=colorscale,
                cmin=cmin,
                cmax=cmax,
                showscale=show_seismic_xline_cb,
                colorbar=seismic_colorbar,
                opacity=seismic_opacity,
                name="Crossline"
            )
        )

        seismic_colorbar_added = True

    # ======================================================
    # TIME SLICE PLANE
    # ======================================================
    if show_time:

        X_t = np.tile(crosslines, (n_il, 1))
        Y_t = np.tile(inlines[:, None], (1, n_xl))
        Z_t = np.full((n_il, n_xl), times[t])

        fig.add_trace(
            go.Surface(
                x=X_t,
                y=Y_t,
                z=Z_t,
                surfacecolor=time_slice * gain,
                colorscale=colorscale,
                cmin=cmin,
                cmax=cmax,
                showscale=show_seismic_time_cb,
                colorbar=seismic_colorbar,
                opacity=seismic_opacity,
                name="Time Slice"
            )
        )

        seismic_colorbar_added = True

    # ==================================================
    # HORIZON SURFACES
    # ==================================================
    if ("horizon_3d_data" in st.session_state and show_horizon_surface):
        horizons = st.session_state["horizon_3d_data"]
        visible = [
            h for h in st.session_state.get(
                "visible_horizons_3d_3dviewer",
                []
            )
            if h in horizons
        ]

        for idx, hz_name in enumerate(visible):
            hz_info = horizons[hz_name]
            df = hz_info["data"]
            dimension = hz_info.get(
                "dimension",
                "2D"
            )
            color = hz_info["color"]

            if not all(
                c in df.columns
                for c in [
                    "INLINE",
                    "CROSSLINE",
                    "TWT_MS"
                ]
            ):
                continue

            try:

                surface = df.pivot_table(
                    index="INLINE",
                    columns="CROSSLINE",
                    values="TWT_MS",
                    aggfunc="mean"
                )

                if surface.empty:
                    continue

                il_grid = surface.index.values
                xl_grid = surface.columns.values

                X = np.tile(
                    xl_grid,
                    (len(il_grid), 1)
                )

                Y = np.tile(
                    il_grid[:, None],
                    (1, len(xl_grid))
                )

                Z = surface.values
                if horizon_cfg.get("auto", True):

                    hz_cmin = np.nanmin(Z)
                    hz_cmax = np.nanmax(Z)

                else:

                    hz_cmin = horizon_min
                    hz_cmax = horizon_max
                fig.add_trace(
                    go.Surface(
                        x=X,
                        y=Y,
                        z=Z,
                        surfacecolor=Z,
                        colorscale=horizon_cfg["cmap"],
                        cmin=hz_cmin,
                        cmax=hz_cmax,
                        opacity=horizon_cfg["opacity"],
                        showscale=(
                            has_horizon
                            and horizon_cfg["show_colorbar"]
                            and not horizon_colorbar_added
                        ),
                        colorbar=(
                            horizon_colorbar
                            if (
                                has_horizon
                                and horizon_cfg["show_colorbar"]
                                and not horizon_colorbar_added
                            )
                            else None
                        ),
                        name=hz_name
                    )
                )
                horizon_colorbar_added = True

            except Exception:
                pass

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

