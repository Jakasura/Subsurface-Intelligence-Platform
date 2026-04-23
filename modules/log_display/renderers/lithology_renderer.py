# renderers/lithology_renderer.py

def render_lithology_track(
    fig,
    lith_data,
    track_row,
    track_col,
    total_tracks,
    mode="png",              # "png" or "pattern"
    pattern_images=None,
    theme="dark"
):
    """
    Main lithology renderer.

    mode:
        - "png"      → tiled PNG
        - "pattern"  → plotly shape pattern
    """

    if not lith_data:
        return

    if mode == "png":
        try:
            _render_png(
                fig, lith_data, track_row, track_col,
                total_tracks, pattern_images
            )
        except Exception:
            # fallback ke pattern
            _render_pattern(
                fig, lith_data, track_row, track_col,
                total_tracks, theme
            )

    else:
        _render_pattern(
            fig, lith_data, track_row, track_col,
            total_tracks, theme
        )
		
		
from PIL import Image
from math import ceil
import plotly.graph_objects as go


def _render_png(
    fig,
    lith_data,
    track_row,
    track_col,
    total_tracks,
    pattern_images
):

    fig.add_trace(
        go.Scatter(
            x=[0, 100],
            y=[lith_data[0]["top"], lith_data[-1]["bottom"]],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip"
        ),
        row=track_row,
        col=track_col
    )

    subplot = fig.get_subplot(track_row, track_col)
    xref = subplot.xaxis.anchor.replace("y", "x")
    yref = subplot.yaxis.anchor.replace("x", "y")

    for zone in lith_data:

        top = zone["top"]
        bottom = zone["bottom"]

        for lith, data in zone["lith"].items():

            if not pattern_images or lith not in pattern_images:
                continue

            img = Image.open(pattern_images[lith])

            x_min = data["x_min"]
            x_max = data["x_max"]

            n_tiles_x = max(1, ceil((x_max - x_min) / 8))
            n_tiles_y = max(1, ceil((bottom - top) / 8))

            sizex_tile = (x_max - x_min) / n_tiles_x
            sizey_tile = (bottom - top) / n_tiles_y

            for i in range(n_tiles_x):
                for j in range(n_tiles_y):

                    fig.add_layout_image(
                        dict(
                            source=img,
                            xref=xref,
                            yref=yref,
                            x=x_min + i * sizex_tile,
                            y=top + j * sizey_tile,
                            sizex=sizex_tile,
                            sizey=sizey_tile,
                            sizing="fill",
                            layer="below",
                            xanchor="left",
                            yanchor="top"
                        )
                    )
					
def _render_pattern(
    fig,
    lith_data,
    track_row,
    track_col,
    total_tracks,
    theme="dark"
):

    fig.add_trace(
        go.Scatter(
            x=[0, 100],
            y=[lith_data[0]["top"], lith_data[-1]["bottom"]],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip"
        ),
        row=track_row,
        col=track_col
    )

    for zone in lith_data:

        top = zone["top"]
        bottom = zone["bottom"]

        for lith, data in zone["lith"].items():

            x_min = data["x_min"]
            x_max = data["x_max"]

            color = data.get("color", "#cccccc")

            fig.add_shape(
                type="rect",
                x0=x_min,
                x1=x_max,
                y0=top,
                y1=bottom,
                fillcolor=color,
                line=dict(width=0.5, color="black"),
                row=track_row,
                col=track_col
            )