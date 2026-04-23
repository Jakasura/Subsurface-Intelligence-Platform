import plotly.graph_objects as go
import numpy as np
from PIL import Image
import requests
from io import BytesIO

def load_image(path: str):
    try:
        if path.startswith("http"):
            r = requests.get(path)
            return Image.open(BytesIO(r.content))
        else:
            return Image.open(path)
    except:
        return None


def map_colormap(name: str):
    cmap = name.lower()

    return {
        "density": "Viridis",   # 🔥 mapping custom → valid plotly
        "viridis": "Viridis",
        "hot": "Hot",
        "seismic": "RdBu",      # 🔥 fix ini juga
    }.get(cmap, "Viridis")

def build_plotly_colorscale(gradient_json: dict):
    gradients = gradient_json["resource"]["gradients"]

    colorscale = []
    for g in gradients:
        colorscale.append([g["position"], g["color"]])

    return colorscale

def render_image_track(fig, track, depth, row, col):

    cfg = track.image_config
    if not cfg:
        return

    z = np.array(cfg.matrix)
    y = np.array(cfg.depth)

    # =========================
    # ORIENTATION
    # =========================
    if cfg.orientation == "reverse":
        z = np.flip(z, axis=1)

    if cfg.shift != 0:
        z = np.roll(z, int(cfg.shift), axis=1)

    # =========================
    # X AXIS MAPPING (🔥 PENTING)
    # =========================
    n_channels = z.shape[1]

    left = getattr(cfg, "left_value", None)
    right = getattr(cfg, "right_value", None)

    if left is not None and right is not None:
        x_vals = np.linspace(left, right, n_channels)
    else:
        x_vals = np.arange(n_channels)

    # =========================
    # COLOR MAP
    # =========================
    if isinstance(cfg.colormap, dict):

        colorscale = build_plotly_colorscale(cfg.colormap)

        zmin = cfg.colormap["resource"].get("minValue")
        zmax = cfg.colormap["resource"].get("maxValue")

        if zmin is not None and zmax is not None:
            z = np.clip(z, zmin, zmax)

    else:
        colorscale = map_colormap(cfg.colormap)
        zmin = None
        zmax = None

    # =========================
    # PLOT
    # =========================
    fig.add_trace(go.Heatmap(
        z=z,
        x=x_vals,   # 🔥 INI KUNCI
        y=y,
        colorscale=colorscale,
        zmin=zmin,
        zmax=zmax,
        zsmooth="best",
        showscale=False,
        hovertemplate=
            "Value: %{z}<br>" +
            "X: %{x}<extra></extra>"
    ), row=row, col=col)

    # =========================
    # 🔥 UPDATE X AXIS RANGE
    # =========================
    if left is not None and right is not None:
        fig.update_xaxes(
            range=[left, right],
            row=row,
            col=col
        )