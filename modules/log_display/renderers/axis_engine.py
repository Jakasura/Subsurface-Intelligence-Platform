# renderers/axis_engine.py


# =========================================================
# DEPTH AXIS CONFIGURATION (GLOBAL)
# =========================================================
def configure_depth_axis(
    fig,
    total_tracks,
    depth_min=None,
    depth_max=None,
    depth_model=None,
    reverse=True,
    theme_cfg=None,
    data_row=3
):

    if theme_cfg is None:
        theme_cfg = {
            "grid_color": "gray",
            "axis_color": "black",
            "font_color": "black"
        }

    axis_color = theme_cfg["axis_color"]
    gridcolor = theme_cfg["grid_color"]
    font_color = theme_cfg["font_color"]
    """
    Configure global Y axis (Depth) for all track data rows.

    Supports:
    - Legacy mode (depth_min, depth_max)
    - Window mode (depth_model.view_min / view_max)

    Depth axis akan sama untuk semua track.
    Hanya diterapkan pada data row (default row=2).
    """

    # =====================================================
    # DETERMINE DEPTH RANGE
    # =====================================================

    if depth_model is not None:
        dmin = depth_model.view_min
        dmax = depth_model.view_max
    else:
        if depth_min is None or depth_max is None:
            raise ValueError(
                "Either depth_model or depth_min/depth_max must be provided"
            )
        dmin = depth_min
        dmax = depth_max

    # Reverse axis (Depth increases downward)
    if reverse:
        y_range = [dmax, dmin]
    else:
        y_range = [dmin, dmax]

    # =====================================================
    # APPLY TO ALL TRACKS (DATA ROW ONLY)
    # =====================================================

    for col in range(1, total_tracks + 1):
        fig.update_yaxes(
            range=y_range,
            autorange=False,
            showline=True,
            linecolor=axis_color,
            tickfont=dict(color=font_color),
            tickcolor=axis_color,
            gridcolor=gridcolor,
            row=data_row,
            col=col
        )


# =========================================================
# LITHOLOGY TRACK X AXIS
# =========================================================
def configure_lithology_xaxis(
    fig,
    track_row,
    track_col,
    theme_cfg=None
):

    if theme_cfg is None:
        theme_cfg = {
            "axis_color": "black",
            "font_color": "black"
        }

    axis_color = theme_cfg["axis_color"]
    font_color = theme_cfg["font_color"]
    
    """
    Lithology track selalu 0–100 (Volume %)
    """

    fig.update_xaxes(
        range=[0, 1],
        autorange=False,
        title="Volume (%)",
        showline=False,
        linecolor=axis_color,
        title_font=dict(color="white"),
        tickfont=dict(color="white"),
        tickcolor=axis_color,
        row=track_row,
        col=track_col,
        fixedrange=True,
        showgrid=False,
    )

# =========================================================
# CURVE TRACK X AXIS
# =========================================================
def configure_curve_xaxis(
    fig,
    track_config,
    track_row,
    track_col,
    df,
    theme_cfg=None
):

    if theme_cfg is None:
        theme_cfg = {
            "grid_color": "gray",
            "axis_color": "black",
            "font_color": "black"
        }

    gridcolor = theme_cfg["grid_color"]
    axis_color = theme_cfg["axis_color"]
    font_color = theme_cfg["font_color"]

    curves = getattr(track_config, "curves", [])
    xscale = getattr(track_config, "xscale", "linear")

    x_min = None
    x_max = None

    for curve in curves:

        curve_name = getattr(curve, "name", None)

        if curve_name not in df.columns:
            continue

        cmin = getattr(curve, "xmin", None)
        cmax = getattr(curve, "xmax", None)

        if cmin is None:
            cmin = df[curve_name].min()

        if cmax is None:
            cmax = df[curve_name].max()

        if x_min is None or cmin < x_min:
            x_min = cmin

        if x_max is None or cmax > x_max:
            x_max = cmax

    if x_min is None:
        x_min = 0

    if x_max is None:
        x_max = 1

    fig.update_xaxes(
        range=[x_min, x_max],
        type="log" if xscale == "log" else "linear",
        autorange=False,

        showline=True,
        linecolor=axis_color,

        tickfont=dict(color=font_color),
        tickcolor=axis_color,

        showgrid=True,
        gridcolor=gridcolor,

        zeroline=False,

        row=track_row,
        col=track_col
    )
    
# =========================================================
# MASTER AXIS CONFIGURATOR
# =========================================================

def configure_axes(
    fig,
    config,
    data_row=2
):
    """
    Unified axis controller.
    Dipanggil sekali dari figure_builder.
    """

    total_tracks = len(config.get("tracks", []))
    theme = config.get("theme", "dark")
    reverse_depth = config.get("reverse_depth", True)
    depth_range = config.get("depth_range")

    # =====================================================
    # DEPTH AXIS (GLOBAL)
    # =====================================================
    if depth_range:
        configure_depth_axis(
            fig=fig,
            total_tracks=total_tracks,
            depth_min=depth_range[0],
            depth_max=depth_range[1],
            reverse=reverse_depth,
            theme=theme,
            data_row=data_row
        )

    # =====================================================
    # PER TRACK X AXIS
    # =====================================================
    df = config.get("dataframe")

    for i, track in enumerate(config.get("tracks", []), start=1):

        if track["type"] == "curve":

            track_config = {
                "curves": [
                    {
                        "name": c["name"],
                        "min": c.get("xmin"),
                        "max": c.get("xmax"),
                    }
                    for c in track.get("curves", [])
                ],
                "xscale": track.get("curves", [{}])[0].get("scale", "linear")
            }

            configure_curve_xaxis(
                fig=fig,
                track_config=track_config,
                track_row=data_row,
                track_col=i,
                df=df,
                theme=theme
            )

        elif track["type"] == "lithology":

            configure_lithology_xaxis(
                fig=fig,
                track_row=data_row,
                track_col=i,
                theme=theme
            )