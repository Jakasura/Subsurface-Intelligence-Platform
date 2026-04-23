import streamlit as st
import pandas as pd
from modules.log_display.utils.color_utils import hex_to_rgba

# ======================================
# RENDER ZONES
# ======================================
def render_zones(
    fig,
    zones,
    track_row,
    track_col,
):

    if not zones:
        return

    for z in zones:

        # support dict or ZoneConfig
        if isinstance(z, dict):
            z_top = float(z.get("top", 0))
            z_bottom = float(z.get("bottom", 0))
            z_label = z.get("label") or z.get("name") or "Zone"
            z_color = z.get("color", "#888888")
            alpha = float(z.get("alpha", 0.2))

        else:  # ZoneConfig object
            z_top = float(z.top)
            z_bottom = float(z.bottom)
            z_label = z.name
            z_color = z.color
            alpha = 0.2

        fig.add_shape(
            type="rect",
            x0=0,
            x1=1,
            y0=z_top,
            y1=z_bottom,
            xref="x domain",
            yref="y",
            fillcolor=hex_to_rgba(z_color, alpha),
            line=dict(width=0),
            layer="below",
            row=track_row,
            col=track_col,
        )

        fig.add_annotation(
            x=0.5,
            y=(z_top + z_bottom) / 2,
            xref="x domain",
            yref="y",
            text=z_label,
            showarrow=False,
            xanchor="center",
            font=dict(
                size=16,        # 🔥 ubah ukuran di sini
                color="black",  # optional: warna teks
                family="Arial"  # optional: font
            ),
            row=track_row,
            col=track_col,
        )
            
# ======================================
# BACKWARD COMPATIBILITY
# ======================================
def plot_zonation_track(
    fig,
    zones,
    track_row,
    track_col,
):
    return render_zones(
        fig=fig,
        zones=zones,
        track_row=track_row,
        track_col=track_col,
    )