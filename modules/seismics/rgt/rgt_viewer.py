import numpy as np
import streamlit as st
import plotly.graph_objects as go
from plotly.colors import get_colorscale
from plotly.colors import qualitative
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter1d
from scipy.signal import savgol_filter

def _seismic_clip(data, pct=99):

    vmax = np.percentile(
        np.abs(data),
        pct
    )

    return -vmax, vmax

def _normalize_rgt(rgt):

    # RGT model output
    # (T,H,W)

    if rgt.shape[0] > rgt.shape[1] and rgt.shape[0] > rgt.shape[2]:

        return np.transpose(
            rgt,
            (1, 2, 0)
        )

    return rgt

def _get_horizon_levels(
    rgt,
    n_levels=45
):

    return np.linspace(
        float(rgt.min()) + 0.02,
        float(rgt.max()) - 0.02,
        n_levels
    )

def _normalize_shape(rgt):

    shape = rgt.shape

    # model output biasanya
    # (T,H,W)

    if shape[0] > shape[1] and shape[0] > shape[2]:

        return np.transpose(
            rgt,
            (1, 2, 0)
        )

    return rgt

def _generate_horizon_surfaces(rgt, n_horizons=20):
    levels = np.linspace(
        np.min(rgt),
        np.max(rgt),
        n_horizons
    )

    horizons = []
    for level in levels:
        hz = np.argmax(rgt >= level, axis=2)
        horizons.append(hz.astype(np.float32))
    return horizons

@st.cache_data(show_spinner=False)
def _cached_horizon_surfaces(_rgt_bytes, rgt_shape, n_horizons):
    rgt = np.frombuffer(_rgt_bytes, dtype=np.float32).reshape(rgt_shape)
    return _generate_horizon_surfaces(rgt, n_horizons)

def render_rgt_2d_viewer(rgt, seismic=None, header=None):
    st.subheader("RGT 2D Viewer")
    rgt = _normalize_rgt(rgt)
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        direction = st.selectbox(
            "Section",
            ["Inline", "Crossline"],
            key="rgt2d_direction"
        )

        n_horizons = st.slider(
            "Horizons",
            5,
            100,
            45,
            key="rgt2d_horizons"
        )

    with col2:
        seismic_cmap = st.selectbox(
            "Seismic Color",
            ["rdbu", "balance", "gray", "viridis", "turbo"],
            index=0,
            key="rgt_seismic_cmap"
        )

        gain = st.select_slider(
            "Amplitude Gain",
            options=[0.5, 1.0, 1.5, 2.0, 3.0],
            value=1.0,
            key="rgt_gain"
        )

    with col3:
        colorscale = st.selectbox(
            "Colormap RGT",
            ["Turbo", "Jet", "Viridis", "Plasma", "Inferno", "Cividis"],
            key="rgt2d_cmap"
        )

        reverse = st.checkbox(
            "Reverse Color RGT",
            False,
            key="rgt2d_reverse"
        )

    with col4:
        center_zero = st.toggle(
            "Center Zero",
            value=True,
            key="rgt_center_zero"
        )

        smooth_horizon = st.toggle(
            "Smooth Horizon",
            value=True,
            key="rgt2d_smooth"
        )
    # ==========================
    # Horizon Smoothing Control
    # ==========================
    smooth_mode = "Auto"

    if smooth_horizon:

        with st.expander(
            "⚙️ Horizon Smoothing Control",
            expanded=False
        ):

            smooth_mode = st.radio(
                "Smoothing Mode",
                [
                    "Auto",
                    "Manual"
                ],
                horizontal=True,
                key="rgt2d_smooth_mode"
            )


            if smooth_mode == "Manual":

                c1, c2, c3, c4 = st.columns(4)


                with c1:
                    smooth_window = st.slider(
                        "Smooth Window",
                        5,
                        51,
                        21,
                        step=2,
                        key="rgt2d_smooth_window"
                    )


                with c2:
                    smooth_poly = st.slider(
                        "Poly Order",
                        1,
                        5,
                        3,
                        key="rgt2d_smooth_poly"
                    )


                with c3:
                    gaussian_sigma = st.slider(
                        "Gaussian Sigma",
                        0.0,
                        10.0,
                        3.0,
                        step=0.5,
                        key="rgt2d_sigma"
                    )


                with c4:
                    interp_points = st.slider(
                        "Curve Resolution",
                        200,
                        2000,
                        800,
                        step=100,
                        key="rgt2d_interp"
                    )

            else:

                # Auto Parameter
                smooth_window = None
                smooth_poly = 3
                gaussian_sigma = None
                interp_points = 800

    if reverse:
        colorscale += "_r"

    # ==========================
    # LEGACY MODE
    # ==========================
    if seismic is None or rgt.ndim != 3:
        rgt_display = rgt
        if rgt_display.ndim == 2 and rgt_display.shape[0] > rgt_display.shape[1]:
            rgt_display = rgt_display.T

        fig = go.Figure()
        fig.add_trace(
            go.Heatmap(
                z=rgt_display,
                colorscale=colorscale,
                colorbar=dict(title="RGT")
            )
        )

        fig.update_layout(height=700)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, use_container_width=True)
        return

    # ==========================
    # INTERPRETATION MODE
    # ==========================
    n_il, n_xl, n_t = seismic.shape
    sample_interval = header.get("sample_interval_ms", 1.0)
    times = np.arange(n_t) * sample_interval
    inlines = np.asarray(
        header.get(
            "inlines",
            np.arange(n_il)
        )
    )

    crosslines = np.asarray(
        header.get(
            "crosslines",
            np.arange(n_xl)
        )
    )

    x_label = ""
    y_label = ""

    if direction == "Inline":
        selected_inline = st.select_slider(
            "Inline",
            options=inlines.tolist(),
            value=inlines[len(inlines)//2],
            key="rgt_inline"
        )

        idx = np.where(inlines == selected_inline)[0][0]
        seis_sec = seismic[idx, :, :]
        rgt_sec = rgt[idx, :, :]
        x_vals = crosslines
        y_vals = times
        x_label = "Crossline"
        y_label = "Time (ms)"
        title = f"Inline {selected_inline}"

    else:
        selected_xline = st.select_slider(
            "Crossline",
            options=crosslines.tolist(),
            value=crosslines[len(crosslines)//2],
            key="rgt_xline"
        )
        idx = np.where(crosslines == selected_xline)[0][0]
        seis_sec = seismic[:, idx, :]
        rgt_sec = rgt[:, idx, :]
        x_vals = inlines
        y_vals = times
        x_label = "Inline"
        y_label = "Time (ms)"
        title = f"Crossline {selected_xline}"

    # Apply Gain
    seis_sec *= gain

    # Display Limits
    if center_zero:
        vmax = np.percentile(np.abs(seis_sec), 99)
        zmin, zmax = -vmax, vmax
    else:
        zmin = float(seis_sec.min())
        zmax = float(seis_sec.max())

    levels = _get_horizon_levels(rgt, n_horizons)

    c1, c2, c3 = st.columns(3)
    aspect_ratio = len(x_vals) / len(y_vals)

    # Seismic
    with c1:
        fig = go.Figure()
        fig.add_trace(
            go.Heatmap(
                z=seis_sec.T,
                x=x_vals,
                y=y_vals,
                reversescale=True,
                colorscale=seismic_cmap,
                zmin=zmin,
                zmax=zmax
            )
        )
        fig.update_layout(
            title="Seismic",
            xaxis_title=x_label,
            yaxis_title=y_label,
            height=650
        )
        fig.update_yaxes(
            scaleanchor="x",
            scaleratio=1 / aspect_ratio,
            autorange="reversed"
        )

        st.plotly_chart(fig, use_container_width=True)

    # RGT
    with c2:
        fig = go.Figure()
        fig.add_trace(
            go.Heatmap(
                z=rgt_sec.T,
                x=x_vals,
                y=y_vals,
                colorscale=colorscale
            )
        )
        fig.update_layout(
            title="RGT",
            xaxis_title=x_label,
            yaxis_title=y_label,
            height=650
        )
        fig.update_yaxes(
            scaleanchor="x",
            scaleratio=1 / aspect_ratio,
            autorange="reversed"
        )

        st.plotly_chart(fig, use_container_width=True)

    if "rgt_horizon_2d" not in st.session_state:
        st.session_state["rgt_horizon_2d"] = []

    st.session_state["rgt_horizon_2d"] = []

    # Seismic + Horizons
    with c3:
        fig = go.Figure()
        fig.add_trace(
            go.Heatmap(
                z=seis_sec.T,
                x=x_vals,
                y=y_vals,
                reversescale=True,
                colorscale=seismic_cmap,
                zmin=zmin,
                zmax=zmax,
                showscale=False,
                name="Seismic"
            )
        )

        horizon_colors = qualitative.Dark24
        for i, level in enumerate(levels):
            mask = np.isclose(
                rgt_sec.T,
                level,
                atol=(levels[1] - levels[0]) / 2
            )
            yy, xx = np.where(mask)
            if len(xx) == 0:
                continue

            # Extract Horizon Line
            unique_x = np.unique(xx)
            line_x = []
            line_y = []

            for x in unique_x:
                y_candidates = yy[xx == x]
                if len(y_candidates):
                    y_index = int(np.median(y_candidates))
                    line_x.append(x_vals[x])
                    line_y.append(y_vals[y_index])

            if len(line_x) < 2:
                continue


            line_x = np.array(line_x)
            line_y = np.array(line_y)
            order = np.argsort(line_x)
            line_x = line_x[order]
            line_y = line_y[order]

            # Horizon Smoothing
            smooth_x = line_x.copy()
            smooth_y = line_y.copy()
            if smooth_horizon and len(line_x) > 10:
                if smooth_mode == "Auto":
                    smooth_window = min(max(11, len(line_y)//8), 51)

                    if smooth_window % 2 == 0:
                        smooth_window += 1
                    gaussian_sigma = max(1, len(line_y)/300)
                    interp_points = max(500, len(line_x)*5)
                    smooth_poly = 3

                win = min(smooth_window, len(line_y)//2*2-1)

                if win >= 5:
                    smooth_y = savgol_filter(
                        line_y,
                        window_length=win,
                        polyorder=min(
                            smooth_poly,
                            win-1
                        )
                    )


                if gaussian_sigma > 0:
                    smooth_y = gaussian_filter1d(smooth_y, sigma=gaussian_sigma)

                smooth_x = np.linspace(
                    line_x.min(),
                    line_x.max(),
                    interp_points
                )

                spline = make_interp_spline(line_x, smooth_y, k=2)
                smooth_y = spline(smooth_x)

            # ==========================
            # STORE VIEW HORIZON
            # ==========================

            if "rgt_horizon_2d" not in st.session_state:
                st.session_state["rgt_horizon_2d"] = []


            st.session_state["rgt_horizon_2d"].append(
                {
                    "id": i + 1,
                    "x": smooth_x,
                    "y": smooth_y,
                    "rgt_level": level,
                    "direction": direction,
                    "section": (
                        selected_inline
                        if direction == "Inline"
                        else selected_xline
                    ),
                    "smooth": smooth_horizon
                }
            )

            fig.add_trace(
                go.Scatter(
                    x=smooth_x,
                    y=smooth_y,
                    mode="lines",
                    line=dict(
                        color=horizon_colors[
                            i % len(horizon_colors)
                        ],
                        width=2
                    ),
                    name=f"Horizon {i+1}",
                    legendgroup=f"Horizon_{i+1}",
                    hovertemplate=(
                        f"<b>Horizon {i+1}</b><br>"
                        f"RGT: {level:.2f}<br>"
                        "X: %{x}<br>"
                        "Time: %{y} ms"
                        "<extra></extra>"
                    ),
                    showlegend=True
                )
            )

        # ==========================
        # Layout
        # ==========================
        fig.update_layout(
            title="Seismic + Horizons",
            xaxis_title=x_label,
            yaxis_title=y_label,
            height=650,
            showlegend=True,

            legend=dict(
                title="Horizons",
                x=1.02,
                y=1
            )
        )

        fig.update_yaxes(
            scaleanchor="x",
            scaleratio=1 / aspect_ratio,
            autorange="reversed"
        )

        st.plotly_chart(fig, use_container_width=True)

def render_rgt_3d_rgt_horizons(rgt, seismic=None, header=None):
    st.subheader("RGT + Horizon Surfaces")
    volume = _normalize_shape(rgt)
    n_il, n_xl, n_t = seismic.shape
    sample_interval = header.get("sample_interval_ms", 1.0)
    times = np.arange(n_t) * sample_interval
    inlines = np.asarray(header.get("inlines", np.arange(n_il)))
    crosslines = np.asarray(header.get("crosslines", np.arange(n_xl)))

    with st.expander("Seismic Settings", expanded=False):
        col1,col2,col3= st.columns(3)
        with col1:
            show_inline = st.checkbox("Show", True, key="show_inline_3d")
            selected_inline = st.select_slider(
                "Inline",
                options=inlines.tolist(),
                value=inlines[len(inlines)//2],
                key="rgt3d_inline"
            )

            il = np.where(inlines == selected_inline)[0][0]
            cmap = st.selectbox(
                "Colormap",
                [
                    "RdBu",
                    "Jet",
                    "Turbo",
                    "Viridis",
                    "Plasma"
                ],
                key="rgt3d_rgt_cmap"
            )
        with col2:
            show_xline = st.checkbox("Show", True, key="show_xline_3d")
            selected_xline = st.select_slider(
                "Crossline",
                options=crosslines.tolist(),
                value=crosslines[len(crosslines)//2],
                key="rgt3d_xline"
            )

            xl = np.where(crosslines == selected_xline)[0][0]
            opacity = st.slider(
                "Opacity",
                0.1,
                1.0,
                0.9,
                0.05,
                key="rgt3d_rgt_opacity"
            )

        with col3:
            show_timeslice = st.checkbox("Show", False, key="show_ts_3d")
            selected_time = st.select_slider(
                "Time Slice (ms)",
                options=times.tolist(),
                value=times[len(times)//2],
                key="rgt3d_time"
            )
            ts = np.where(times == selected_time)[0][0]
            reverse = st.checkbox(
                "Reverse",
                False,
                key="rgt3d_rgt_reverse"
            )

    with st.expander("Horizon Settings", expanded=False):
        cola, colb, colc, cold = st.columns(4)
        with cola:
            show_horizons = st.checkbox(
                "Show Horizon Surfaces",
                False,
                key="rgt3d_show_hz"
            )
            n_horizons = st.slider(
                "Number of Horizons",
                1,
                100,
                20,
                key="rgt3d_nhz"
            )
        with colb:
            show_horizon_colorbar = st.checkbox(
                "Show Horizon Color",
                True,
                key="rgt3d_hz_colorbar"
            )
            horizon_cmap = st.selectbox(
                "Horizon Colormap",
                [
                    "Turbo",
                    "Jet",
                    "RdBu",
                    "Viridis",
                    "Plasma"
                ],
                key="rgt3d_hz_cmap"
            )
        with colc:
            horizon_reverse = st.checkbox(
                "Reverse Horizon",
                False,
                key="rgt3d_hz_reverse"
            )
            horizon_opacity = st.slider(
                "Horizon Opacity",
                0.01,
                1.0,
                0.15,
                0.01
            )
        with cold:
            horizon_color_mode = st.selectbox("Color Range", ["Auto", "Manual"], key="rgt3d_hz_color_mode")
            horizon_cmin_manual = float(times.min())
            horizon_cmax_manual = float(times.max())
            if horizon_color_mode == "Manual":
                col12, col23 = st.columns(2)
                with col12:
                    horizon_cmin_manual = st.number_input(
                        "Min Color",
                        value=float(times.min()),
                        step=10.0,
                        key="rgt3d_hz_cmin"
                    )
                with col23:
                    horizon_cmax_manual = st.number_input(
                        "Max Color",
                        value=float(times.max()),
                        step=10.0,
                        key="rgt3d_hz_cmax"
                    )

    # =====================================================
    # Horizon selection state
    # =====================================================
    if "selected_horizons_3d" not in st.session_state:
        st.session_state.selected_horizons_3d = []

    if "show_horizon_panel" not in st.session_state:
        st.session_state.show_horizon_panel = True

    selected_horizons = st.session_state.selected_horizons_3d.copy()
    if show_horizons:
        toolbar_col, _ = st.columns([2,18])
        with toolbar_col:
            if st.session_state.show_horizon_panel:
                if st.button(
                    "◀ Hide Horizons",
                    key="hide_horizon_panel",
                    type="primary"
                ):
                    st.session_state.show_horizon_panel = False
                    st.rerun()
            else:
                if st.button(
                    "▶ Show Horizons",
                    key="show_horizon_panel_btn",
                    type="primary"
                ):
                    st.session_state.show_horizon_panel = True
                    st.rerun()

    if show_horizons:
        if st.session_state.show_horizon_panel:
            hz_col, view_col = st.columns([1,5])
            with hz_col:
                st.caption("Select Horizons")
                for i in range(n_horizons):
                    checked = st.checkbox(
                        f"Horizon {i+1}",
                        value=(i in st.session_state.selected_horizons_3d),
                        key=f"hz_select_{i}"
                    )
                    if checked:
                        if i not in st.session_state.selected_horizons_3d:
                            st.session_state.selected_horizons_3d.append(i)
                    else:
                        if i in st.session_state.selected_horizons_3d:
                            st.session_state.selected_horizons_3d.remove(i)
                selected_horizons = st.session_state.selected_horizons_3d.copy()
        else:
            view_col = st.container()
    else:
        view_col = st.container()
        st.session_state.selected_horizons_3d = []
        horizon_reverse = False
        show_horizon_colorbar = False
        horizon_cmap = "Turbo"
        horizon_opacity = 0
        n_horizons = 0

    colorscale = get_colorscale(cmap)
    horizon_colorscale = get_colorscale(horizon_cmap)

    if horizon_reverse:
        horizon_colorscale = [[1.0-pos, color] for pos,color in horizon_colorscale]
        horizon_colorscale = sorted(
            horizon_colorscale,
            key=lambda x:x[0]
        )

    cmin = np.nanmin(volume)
    cmax = np.nanmax(volume)

    if reverse:
        colorscale = [[1.0 - pos, color] for pos, color in colorscale]
        colorscale = sorted(colorscale, key=lambda x:x[0])
   
    show_rgt_colorbar_inline = show_inline
    show_rgt_colorbar_xline = ((not show_inline) and show_xline)
    show_rgt_colorbar_timeslice = (
        (not show_inline)
        and (not show_xline)
        and show_timeslice
    )

    has_rgt = (show_inline or show_xline or show_timeslice)
    has_horizon = (show_horizons and len(selected_horizons) > 0)

    if has_rgt and has_horizon:
        rgt_colorbar = dict(
            title="RGT",
            x=1.02,
            y=0.75,
            len=0.40
        )

        horizon_colorbar = dict(
            title="Horizon Time (ms)",
            x=1.02,
            y=0.25,
            len=0.40
        )

    elif has_rgt:
        rgt_colorbar = dict(
            title="RGT",
            x=1.02,
            y=0.50,
            len=0.80
        )
        horizon_colorbar = None

    elif has_horizon:
        rgt_colorbar = None
        horizon_colorbar = dict(
            title="Horizon Time (ms)",
            x=1.02,
            y=0.50,
            len=0.80
        )
    else:
        rgt_colorbar = None
        horizon_colorbar = None

    fig = go.Figure()
    if show_inline:
        YY, ZZ = np.meshgrid(crosslines, times)
        XX = np.full(YY.shape, selected_inline)
        fig.add_trace(
            go.Surface(
                x=XX,
                y=YY,
                z=ZZ,
                surfacecolor=volume[il,:,:].T,
                opacity=opacity,
                colorscale=colorscale,
                reversescale=True,
                cmin=cmin,
                cmax=cmax,
                showscale=show_rgt_colorbar_inline,
                colorbar=rgt_colorbar,
                name=f"Inline {selected_inline}"
            )
        )

    if show_xline:
        XX, ZZ = np.meshgrid(inlines, times)
        YY = np.full(XX.shape, selected_xline)
        fig.add_trace(
            go.Surface(
                x=XX,
                y=YY,
                z=ZZ,
                surfacecolor=volume[:,xl,:].T,
                colorscale=colorscale,
                reversescale=True,
                cmin=cmin,
                cmax=cmax,
                opacity=opacity,
                showscale=show_rgt_colorbar_xline,
                colorbar=rgt_colorbar,
                name=f"Crossline {selected_xline}"
            )
        )

    if show_timeslice:
        XX, YY = np.meshgrid(inlines, crosslines, indexing="ij")
        ZZ = np.full(XX.shape, selected_time)
        fig.add_trace(
            go.Surface(
                x=XX,
                y=YY,
                z=ZZ,
                surfacecolor=volume[:,:,ts],
                colorscale=colorscale,
                reversescale=True,
                cmin=cmin,
                cmax=cmax,
                opacity=opacity,
                showscale=show_rgt_colorbar_timeslice,
                colorbar=rgt_colorbar,
                name=f"{selected_time:.0f} ms"
            )
        )

    if show_horizons and len(selected_horizons) > 0:
        rgt_bytes = volume.astype(np.float32).tobytes()
        horizons = _cached_horizon_surfaces(rgt_bytes, volume.shape, n_horizons)
        all_horizon_times = []
        for hz in horizons:
            hz_idx = np.clip(hz.astype(np.int32), 0, n_t - 1)
            all_horizon_times.append(times[hz_idx])

        if len(all_horizon_times):
            all_horizon_times = np.concatenate([x.ravel() for x in all_horizon_times])
            auto_hz_min = float(np.nanmin(all_horizon_times))
            auto_hz_max = float(np.nanmax(all_horizon_times))

            if horizon_color_mode == "Auto":
                horizon_cmin = auto_hz_min
                horizon_cmax = auto_hz_max
            else:
                horizon_cmin = min(horizon_cmin_manual, horizon_cmax_manual)
                horizon_cmax = max(horizon_cmin_manual, horizon_cmax_manual)
            if horizon_cmin == horizon_cmax:
                horizon_cmax += 1

        else:
            auto_hz_min = float(times.min())
            auto_hz_max = float(times.max())

        XX_HZ, YY_HZ = np.meshgrid(
            inlines,
            crosslines,
            indexing="ij"
        )

        for i, hz in enumerate(horizons):
            if i not in selected_horizons:
                continue

            hz_idx = np.clip(hz.astype(np.int32), 0, n_t - 1)
            hz_time = times[hz_idx]
            fig.add_trace(
                go.Surface(
                    x=XX_HZ,
                    y=YY_HZ,
                    z=hz_time,
                    surfacecolor=hz_time,
                    opacity=horizon_opacity,
                    colorscale=horizon_colorscale,
                    cmin=horizon_cmin,
                    cmax=horizon_cmax,
                    showscale=(show_horizon_colorbar and i == selected_horizons[0]),
                    colorbar=horizon_colorbar,
                    name=f"Horizon {i+1}",
                    legendgroup="Horizons"
                )
            )

    fig.update_layout(
        height=900,
        scene=dict(
            xaxis=dict(
                title="Inline",
                range=[float(inlines.min()), float(inlines.max())]
            ),

            yaxis=dict(
                title="Crossline",
                range=[float(crosslines.min()), float(crosslines.max())]
            ),

            zaxis=dict(
                title="Time (ms)",
                range=[float(times.max()), float(times.min())],
                autorange=False
            ),
            aspectmode="manual",
            aspectratio=dict(
                x=1,
                y=1,
                z=1.5  # 👉 adjust ini (0.2 - 0.6 biasanya enak)
            ),
        )
    )

    with view_col:
        st.plotly_chart(fig, use_container_width=True)

from scipy.ndimage import gaussian_filter

# =====================================================
# 3D HORIZON SMOOTHING
# =====================================================
def smooth_horizon_surface(
    hz_time,
    enabled=True,
    mode="Auto",
    sigma=2.0
):

    if not enabled:
        return hz_time

    hz_time = np.asarray(
        hz_time,
        dtype=np.float32
    )

    if mode == "Auto":
        sigma = max(
            1.0,
            min(hz_time.shape) / 80
        )

    return gaussian_filter(
        hz_time,
        sigma=sigma
    )

def update_horizon_state(
    horizon_id,
    inline,
    crossline,
    twt,
    smooth,
    sigma,
    rgt_level
):

    if (
        "rgt_horizon_3d" not in st.session_state
        or not isinstance(
            st.session_state["rgt_horizon_3d"],
            dict
        )
    ):
        st.session_state["rgt_horizon_3d"] = {}

    key = f"RGT_Horizon_{horizon_id}"

    new_data = {
        "id": horizon_id,
        "inline": inline.copy(),
        "crossline": crossline.copy(),
        "twt_ms": twt.copy(),
        "smooth": smooth,
        "sigma": sigma,
        "rgt_level": rgt_level

    }

    old = st.session_state["rgt_horizon_3d"].get(key)
    if old is None:
        st.session_state["rgt_horizon_3d"][key] = new_data
    else:
        if (
            old["smooth"] != smooth
            or
            old["sigma"] != sigma
        ):
            st.session_state["rgt_horizon_3d"][key] = new_data

def render_rgt_3d_seismic_horizons(rgt, seismic, header=None):
    st.subheader("Seismic + Horizon Surfaces")
    volume = _normalize_shape(rgt)
    n_il, n_xl, n_t = seismic.shape
    sample_interval = header.get("sample_interval_ms", 1.0)
    times = np.arange(n_t) * sample_interval
    inlines = np.asarray(header.get("inlines", np.arange(n_il)))
    crosslines = np.asarray(header.get("crosslines", np.arange(n_xl)))

    # =====================================================
    # SEISMIC SETTINGS
    # =====================================================
    with st.expander("Seismic Settings", expanded=False):
        c1,c2,c3 = st.columns(3)
        with c1:
            show_inline = st.checkbox("Show", True, key="seis_show_inline")
            selected_inline = st.select_slider(
                "Inline",
                options=inlines.tolist(),
                value=inlines[len(inlines)//2],
                key="seis_inline"
            )
            il = np.where(inlines == selected_inline)[0][0]
            seismic_cmap = st.selectbox(
                "Seismic Colormap",
                [
                    "RdBu",
                    "Gray",
                    "Balance",
                    "Turbo",
                    "Viridis"
                ],
                key="seis_3d_cmap"
            )
        with c2:
            show_xline = st.checkbox("Show", True, key="seis_show_xline")
            selected_xline = st.select_slider(
                "Crossline",
                options=crosslines.tolist(),
                value=crosslines[len(crosslines)//2],
                key="seis_xline"
            )
            xl = np.where(crosslines == selected_xline)[0][0]
            opacity = st.slider(
                "Opacity",
                0.1,
                1.0,
                0.85,
                0.05,
                key="seis_opacity"
            )
        with c3:
            show_timeslice = st.checkbox("Show", False, key="seis_show_ts")
            selected_time = st.select_slider(
                "Time Slice (ms)",
                options=times.tolist(),
                value=times[len(times)//2],
                key="seis_time"
            )
            ts = np.where(times == selected_time)[0][0]
            reverse = st.checkbox(
                "Reverse Color",
                False,
                key="seis_reverse"
            )

    # =====================================================
    # HORIZON SETTINGS
    # =====================================================
    with st.expander("Horizon Settings", expanded=False):
        a,b,c,d = st.columns(4)
        with a:
            show_horizons = st.checkbox(
                "Show Horizon Surfaces",
                True,
                key="seis_show_horizon"
            )
            n_horizons = st.slider(
                "Number of Horizons",
                1,
                100,
                20,
                key="seis_horizon_count"
            )
        with b:
            show_horizon_colorbar = st.checkbox(
                "Show Horizon Color",
                True,
                key="seis_horizon_bar"
            )
            horizon_cmap = st.selectbox(
                "Horizon Colormap",
                [
                    "Turbo",
                    "Jet",
                    "RdBu",
                    "Viridis",
                    "Plasma"
                ],
                key="seis_horizon_cmap"
            )
        with c:
            horizon_reverse = st.checkbox(
                "Reverse Horizon",
                False,
                key="seis_horizon_reverse"
            )
            horizon_opacity = st.slider(
                "Horizon Opacity",
                0.01,
                1.0,
                0.15,
                0.01,
                key="seis_horizon_opacity"
            )

        with a:
            smooth_3d = st.toggle(
                "Smooth Horizon",
                value=True,
                key="hz3d_smooth"
            )

        smooth_mode_3d = "Auto"
        sigma_3d = 2.0

        if smooth_3d:
            with b:
                smooth_mode_3d = st.radio(
                    "Smoothing Mode",
                    [
                        "Auto",
                        "Manual"
                    ],
                    horizontal=True,
                    key="hz3d_smooth_mode"
                )

            if smooth_mode_3d == "Manual":

                sigma_3d = st.slider(
                    "Gaussian Sigma",
                    0.1,
                    20.0,
                    3.0,
                    0.1,
                    key="hz3d_sigma"
                )
        with d:
            horizon_color_mode = st.selectbox("Color Range", ["Auto", "Manual"], key="seis_horizon_range")
            horizon_cmin_manual = float(times.min())
            horizon_cmax_manual = float(times.max())

            if horizon_color_mode=="Manual":
                colab, colbc = st.columns(2)
                with colab:
                    horizon_cmin_manual = st.number_input(
                        "Min Color",
                        value=float(times.min()),
                        key="seis_hz_min"
                    )
                with colbc:
                    horizon_cmax_manual = st.number_input(
                        "Max Color",
                        value=float(times.max()),
                        key="seis_hz_max"
                    )

    # =====================================================
    # HORIZON PANEL
    # =====================================================
    if (
        "rgt_horizon_3d" not in st.session_state
        or not isinstance(
            st.session_state["rgt_horizon_3d"],
            dict
        )
    ):
        st.session_state["rgt_horizon_3d"] = {}
    if "seis_selected_horizons_3d" not in st.session_state:
        st.session_state["seis_selected_horizons_3d"] = []
    selected_horizons = (st.session_state
        .seis_selected_horizons_3d
        .copy()
    )
    if "seis_horizon_panel" not in st.session_state:
        st.session_state.seis_horizon_panel=True

    if show_horizons:
        toolbar,_ = st.columns([2,18])
        with toolbar:
            if st.session_state.seis_horizon_panel:
                if st.button("◀ Hide Horizons", type="primary", key="seis_hide_panel"):
                    st.session_state.seis_horizon_panel=False
                    st.rerun()
            else:
                if st.button("▶ Show Horizons", type="primary", key="seis_show_panel"):
                    st.session_state.seis_horizon_panel=True
                    st.rerun()

    if show_horizons:
        if st.session_state.seis_horizon_panel:
            hz_col, view_col = st.columns([1,5])
            with hz_col:
                st.caption("Select Horizons")
                for i in range(n_horizons):
                    checked = st.checkbox(
                        f"Horizon {i+1}",
                        value=(
                            i in st.session_state.seis_selected_horizons_3d
                        ),
                        key=f"seis_hz_{i}"
                    )
                    if checked:
                        if i not in st.session_state.seis_selected_horizons_3d:
                            st.session_state.seis_selected_horizons_3d.append(i)
                    else:
                        if i in st.session_state.seis_selected_horizons_3d:
                            st.session_state.seis_selected_horizons_3d.remove(i)
                    selected_horizons = (
                        st.session_state
                        .seis_selected_horizons_3d
                        .copy()
                    )
        else:
            view_col = st.container()
            selected_horizons = (
                st.session_state
                .seis_selected_horizons_3d
                .copy()
            )
    else:
        view_col = st.container()
        st.session_state.seis_selected_horizons_3d = []
        n_horizons = 0

    # =====================================================
    # COLOR
    # =====================================================
    seis_scale = get_colorscale(seismic_cmap)
    if reverse:
        seis_scale = [[1-x,c] for x,c in seis_scale]
        seis_scale.sort()

    hz_scale = get_colorscale(horizon_cmap)

    if horizon_reverse:
        hz_scale=[[1-x,c]for x,c in hz_scale]
        hz_scale.sort()

    zmin,zmax = _seismic_clip(seismic)

    # =====================================================
    # COLORBAR
    # =====================================================
    has_seismic = (
        show_inline or
        show_xline or
        show_timeslice
    )

    has_horizon = (show_horizons and len(selected_horizons)>0)

    if has_seismic and has_horizon:
        seis_bar=dict(
            title="Amplitude",
            x=1.02,
            y=0.75,
            len=0.4
        )
        hz_bar=dict(
            title="Horizon Time (ms)",
            x=1.02,
            y=0.25,
            len=0.4
        )


    elif has_seismic:
        seis_bar = dict(
            title="Amplitude",
            x=1.02,
            y=0.50,
            len=0.80
        )
        hz_bar = None

    elif has_horizon:
        seis_bar = None
        hz_bar = dict(
            title="Horizon Time (ms)",
            x=1.02,
            y=0.50,
            len=0.80
        )

    else:

        seis_bar=None
        hz_bar=None

    fig=go.Figure()
    # =====================================================
    # SEISMIC SURFACES
    # =====================================================
    if show_inline:
        Y,Z=np.meshgrid(crosslines,  times)
        X=np.full(Y.shape, selected_inline)
        fig.add_trace(
            go.Surface(
                x=X,
                y=Y,
                z=Z,
                surfacecolor=seismic[il,:,:].T,
                colorscale=seis_scale,
                reversescale=True,
                cmin=zmin,
                cmax=zmax,
                opacity=opacity,
                colorbar=seis_bar,
                showscale=True,
                name="Inline"
            )
        )

    if show_xline:
        X,Z=np.meshgrid(inlines, times)
        Y=np.full(X.shape, selected_xline)
        fig.add_trace(
            go.Surface(
                x=X,
                y=Y,
                z=Z,
                surfacecolor=seismic[:,xl,:].T,
                colorscale=seis_scale,
                reversescale=True,
                cmin=zmin,
                cmax=zmax,
                opacity=opacity,
                colorbar=seis_bar,
                showscale=False,
                name="Crossline"
            )
        )

    if show_timeslice:
        X,Y=np.meshgrid(inlines, crosslines, indexing="ij")
        Z=np.full(X.shape, selected_time)
        fig.add_trace(
            go.Surface(
                x=X,
                y=Y,
                z=Z,
                surfacecolor=seismic[:,:,ts],
                colorscale=seis_scale,
                reversescale=True,
                cmin=zmin,
                cmax=zmax,
                opacity=opacity,
                colorbar=seis_bar,
                showscale=False,
                name="Time Slice"
            )
        )

    # =====================================================
    # HORIZONS
    # =====================================================
    if show_horizons and len(selected_horizons) > 0:
        rgt_bytes = volume.astype(np.float32).tobytes()
        horizons = _cached_horizon_surfaces(rgt_bytes, volume.shape, n_horizons)
        hz_all=[]
        for hz in horizons:
            hz_idx=np.clip(hz.astype(int), 0, n_t-1)
            hz_all.append(times[hz_idx])
        hz_all=np.concatenate([x.ravel() for x in hz_all])

        if horizon_color_mode=="Auto":
            hz_min=float(hz_all.min())
            hz_max=float(hz_all.max())
        else:
            hz_min=horizon_cmin_manual
            hz_max=horizon_cmax_manual

        X,Y=np.meshgrid(inlines, crosslines, indexing="ij")

        for i,hz in enumerate(horizons):
            if i not in selected_horizons:
                continue

            hz_idx=np.clip(
                hz.astype(int),
                0,
                n_t-1
            )

            hz_time_raw = times[hz_idx]

            hz_time = smooth_horizon_surface(
                hz_time_raw,
                enabled=smooth_3d,
                mode=smooth_mode_3d,
                sigma=sigma_3d
            )
            update_horizon_state(
                horizon_id=i+1,
                inline=X,
                crossline=Y,
                twt=hz_time,
                smooth=smooth_3d,
                sigma=sigma_3d,
                rgt_level=float(
                    np.linspace(
                        volume.min(),
                        volume.max(),
                        n_horizons
                    )[i]
                )
            )
            fig.add_trace(
                go.Surface(
                    x=X,
                    y=Y,
                    z=hz_time,
                    surfacecolor=hz_time,
                    colorscale=hz_scale,
                    cmin=hz_min,
                    cmax=hz_max,
                    opacity=horizon_opacity,
                    showscale=(
                        show_horizon_colorbar
                        and i==selected_horizons[0]
                    ),
                    colorbar=hz_bar,
                    name=f"Horizon {i+1}"
                )
            )

    fig.update_layout(
        height=900,
        scene=dict(
            xaxis_title="Inline",
            yaxis_title="Crossline",
            zaxis=dict(
                title="Time (ms)",
                range=[float(times.max()), float(times.min())],
                autorange=False
            ),

            aspectmode="manual",
            aspectratio=dict(
                x=1,
                y=1,
                z=1.5
            )
        )
    )

    with view_col:
        st.plotly_chart(fig, use_container_width=True)