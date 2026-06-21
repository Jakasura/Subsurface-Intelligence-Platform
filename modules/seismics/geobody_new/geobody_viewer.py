# =====================================================
# 3D INTERACTIVE GEOBODY VIEWER (INLINE / CROSSLINE / TIME)
# =====================================================
def interactive_3d_geobody_viewer(
    cube,
    mask=None,
    header=None,
    key_prefix="geobody3d",
    inline_numbers=None,
    xline_numbers=None,
    horizon_constraint=None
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
    with st.expander("⚙️ Navigation & Settings", expanded=False):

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
            
        gain = st.select_slider(
            "Amplitude Gain",
            options=[0.5, 1.0, 1.5, 2.0, 3.0],
            value=1.0,
            key=f"{key_prefix}_gain"
        )
        
        colorscale_map = {
            "Seismic (Classic)": "RdBu",
            "Gray": "gray",
            "Viridis": "viridis",
            "Turbo": "turbo",
            "IceFire": "icefire",
            "Portland": "portland"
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

    # ==========================================
    # DISPLAY CONTROL
    # ==========================================
    with st.expander("🧭 Display Control", expanded=False):

        c1, c2, c3, c4 = st.columns(4)

        with c1: show_inline = st.checkbox("Inline", True, key=f"{key_prefix}_show_il")
        with c2: show_crossline = st.checkbox("Crossline", False, key=f"{key_prefix}_show_xl")
        with c3: show_time = st.checkbox("Time Slice", False, key=f"{key_prefix}_show_t")
        with c4: show_body = st.checkbox("Geobody", True, key=f"{key_prefix}_show_body")

        opacity_body = st.slider("Geobody Opacity", 0.05, 1.0, 0.3)

        show_horizon = False
        horizon_opacity = 0.7
        if horizon_constraint is not None:
            with st.expander("🗻 Extraction Horizon Display", expanded=False):
                show_horizon = st.checkbox(
                    "Show Constraint Horizon",
                    value=False,
                    key=f"{key_prefix}_show_horizon"
                )
                horizon_opacity = st.slider(
                    "Horizon Opacity",
                    0.05,
                    1.0,
                    0.7,
                    key=f"{key_prefix}_horizon_opacity"
                )

    # ==========================================
    # DATA
    # ==========================================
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

    # ==========================================
    # INLINE
    # ==========================================
    if show_inline:
        X = np.tile(crosslines, (n_t, 1))
        Y = np.full((n_t, n_xl), inlines[il])
        Z = np.tile(times[:, None], (1, n_xl))

        fig.add_trace(go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=inline_slice.T * gain,
            cmin=cmin,
            cmax=cmax,
            colorscale=colorscale,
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
            surfacecolor=crossline_slice.T * gain,
            cmin=cmin,
            cmax=cmax,
            colorscale=colorscale,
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
            surfacecolor=time_slice * gain,
            cmin=cmin,
            cmax=cmax,
            colorscale=colorscale,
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
            st.info(f"Total geobody voxels = {len(x):,}")
            if mode == "Fast (Scatter)":
                total_voxels = len(x)
                max_points = st.slider(
                    "Max Points",
                    100,
                    total_voxels,
                    min(5000, total_voxels),
                    key=f"{key_prefix}_geobody_fast_point"
                )
                geobody_color = st.color_picker(
                    "Geobody Color",
                    value="#00FF00",
                    key=f"{key_prefix}_geobody_color"
                )

                if len(x) > max_points:
                    idx = np.random.choice(len(x), max_points, replace=False)
                    x, y, z = x[idx], y[idx], z[idx]

                fig.add_trace(go.Scatter3d(
                    x=x, y=y, z=z,
                    mode='markers',
                    marker=dict(size=2, color=geobody_color, opacity=0.8),
                    name="Geobody"
                ))

            else:
                total_voxels = len(x)
                max_points = st.slider(
                    "Max Voxels",
                    100,
                    total_voxels,
                    min(5000, total_voxels),
                    key=f"{key_prefix}_geobody_voxels"
                )
                geobody_color = st.color_picker(
                    "Geobody Color",
                    value="#00FF00",
                    key=f"{key_prefix}_geobody_color"
                )
                if len(x) > max_points:
                    idx = np.random.choice(len(x), max_points, replace=False)
                    x, y, z = x[idx], y[idx], z[idx]

                fig.add_trace(go.Scatter3d(
                    x=x, y=y, z=z,
                    mode='markers',
                    marker=dict(size=4, symbol="square", color=geobody_color, opacity=0.9),
                    name="Geobody Dense"
                ))

    # ==========================================
    # HORIZON SURFACE
    # ==========================================
    def add_horizon_surface(hz, name):
        if hz is None:
            return

        if not isinstance(hz, dict):
            return

        twt = hz.get("twt_ms")

        if twt is None:
            return

        if twt.ndim != 2:
            return

        n_il_hz, n_xl_hz = twt.shape

        x = np.linspace(
            crosslines.min(),
            crosslines.max(),
            n_xl_hz
        )

        y = np.linspace(
            inlines.min(),
            inlines.max(),
            n_il_hz
        )

        X, Y = np.meshgrid(
            x,
            y
        )

        fig.add_trace(
            go.Surface(
                x=X,
                y=Y,
                z=twt,
                opacity=horizon_opacity,
                colorscale=[
                    [0, "yellow"],
                    [1, "orange"]
                ],
                showscale=False,
                name=name
            )
        )

    if (show_horizon and horizon_constraint):
        mode = horizon_constraint.get("mode")
        if mode=="horizon":
            add_horizon_surface(
                horizon_constraint["horizon"],
                "Extraction Horizon"
            )

        elif mode=="between":
            add_horizon_surface(
                horizon_constraint["top"],
                "Top Horizon"
            )
            add_horizon_surface(
                horizon_constraint["base"],
                "Base Horizon"
            )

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