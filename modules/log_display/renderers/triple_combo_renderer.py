# renderers/triple_combo_renderer.py

from plotly.graph_objs import Scatter
import numpy as np

from modules.log_display.renderers.shading_renderer import shade_between_curves

# =========================================================
# 🔧 HELPER: BUILD HEADER TEXT
# =========================================================
def build_curve_header_text(curves):
    lines = []

    for c in curves:
        xmin = getattr(c, "xmin", None)
        xmax = getattr(c, "xmax", None)
        name = getattr(c, "name", "")
        unit = getattr(c, "unit", "")
        color = getattr(c, "color", "#000000")

        scale = ""
        if xmin is not None and xmax is not None:
            scale = f"{xmin:g} ─ {xmax:g}"

        title = f"{name} ({unit})" if unit else name

        lines.append(
            f"<span style='color:{color}'><b>{title}</b></span>"
            f"<br><span style='font-size:10px;color:{color}'>{scale}</span>"
        )

    return "<br>".join(lines)


# =========================================================
# 🔧 HELPER: POSITION PER TRACK
# =========================================================
def get_track_positions():
    return {
        "track1": 0.17,
        "track2": 0.50,
        "track3": 0.83
    }

def generate_log_ticks_fixed(xmin, xmax):
    major = []
    minor = []
    xmin = float(xmin)
    xmax = float(xmax)
    pmin = int(np.floor(np.log10(xmin)))
    pmax = int(np.ceil(np.log10(xmax)))

    for p in range(pmin, pmax):
        decade_start = 10**p
        for i in range(1, 11):
            val = decade_start * i
            if xmin <= val <= xmax:
                if i == 1:
                    major.append(val)
                else:
                    minor.append(val)

    # tambahkan xmax jika belum masuk
    if xmax not in major and xmax not in minor:
        major.append(xmax)

    return major, minor

def generate_depth_ticks(depth_min, depth_max, major_step=100, minor_step=20):
    """
    Generate major & minor ticks untuk depth axis (linear)
    """

    major_ticks = np.arange(depth_min, depth_max + major_step, major_step)
    minor_ticks = np.arange(depth_min, depth_max + minor_step, minor_step)

    # buang minor yang overlap dengan major
    minor_ticks = [t for t in minor_ticks if t not in major_ticks]

    return major_ticks.tolist(), minor_ticks

# =========================================================
# 🔧 HELPER: SHADING
# =========================================================
def normalize_to_track(x, xmin, xmax, track_min=0.0, track_max=1.0, reverse=False):
    x = np.clip(x, xmin, xmax)
    if xmax == xmin:
        return np.full_like(x, track_min, dtype=float)

    x_norm = (x - xmin) / (xmax - xmin)

    if reverse:
        x_norm = 1.0 - x_norm

    return track_min + x_norm * (track_max - track_min)


def apply_density_neutron_shading(
    fig,
    depth,
    dens_raw,
    neut_raw,
    dens_cfg,
    neut_cfg,
    row,
    col,
    green_color="rgba(0,128,0,0.30)",
    yellow_color="rgba(255,215,0,0.30)",
    tolerance=0.01
):
    """
    Shading berdasarkan POSISI VISUAL di track, bukan nilai mentah.
    """

    dens_pos = normalize_to_track(
        dens_raw,
        xmin=dens_cfg.xmin,
        xmax=dens_cfg.xmax,
        reverse=getattr(dens_cfg, "reverse", False)
    )

    neut_pos = normalize_to_track(
        neut_raw,
        xmin=neut_cfg.xmin,
        xmax=neut_cfg.xmax,
        reverse=getattr(neut_cfg, "reverse", False)
    )

    depth = np.asarray(depth, dtype=float)
    diff = dens_pos - neut_pos

    for i in range(len(depth) - 1):
        d0, d1 = depth[i], depth[i + 1]

        x_dens = [dens_pos[i], dens_pos[i + 1]]
        x_neut = [neut_pos[i], neut_pos[i + 1]]

        diff0 = diff[i]
        diff1 = diff[i + 1]

        # tidak ada separasi visual
        if abs(diff0) <= tolerance and abs(diff1) <= tolerance:
            continue

        # crossing dalam interval -> skip dulu supaya tidak bikin shading liar
        if diff0 * diff1 < 0:
            continue

        # warna shading berdasarkan posisi visual
        if diff0 > tolerance and diff1 > tolerance:
            fill_color = green_color
        elif diff0 < -tolerance and diff1 < -tolerance:
            fill_color = yellow_color
        else:
            continue

        # polygon kecil untuk interval depth ini
        poly_x = [x_dens[0], x_dens[1], x_neut[1], x_neut[0], x_dens[0]]
        poly_y = [d0, d1, d1, d0, d0]

        fig.add_trace(
            Scatter(
                x=poly_x,
                y=poly_y,
                mode="lines",
                line=dict(width=0),
                fill="toself",
                fillcolor=fill_color,
                hoverinfo="skip",
                showlegend=False
            ),
            row=row,
            col=col
        )

# =========================================================
# 🔧 HELPER: HOVER
# =========================================================
def build_hover_template(curve, track_cfg=None, config=None):
    """
    Reuse hover logic dari curve renderer
    """

    # 🔹 precision fallback chain
    precision = (
        getattr(curve, "hover_precision", None)
        or getattr(track_cfg, "hover_precision", None)
        or getattr(config, "hover_precision", 2)
    )

    # 🔹 show unit
    show_units = True
    if track_cfg and hasattr(track_cfg, "show_units"):
        show_units = track_cfg.show_units
    elif config:
        show_units = getattr(config, "hover_show_units", True)

    unit = f" {curve.unit}" if (curve.unit and show_units) else ""

    # 🔹 enable / disable hover
    if hasattr(curve, "hover_enabled") and not curve.hover_enabled:
        return None

    return (
        f"<b>%{{fullData.name}}</b><br>"
        f"Value: %{{customdata[0]:.{precision}f}}{unit}"
        "<extra></extra>"
    )

# =========================================================
# MAIN RENDER
# =========================================================
def render_triple_combo_track(fig, df, depth, track_config, row=3, start_col=1, las=None, config=None):

    base_yaxis = f"y{row}"

    STYLE_MAP = {
        "solid": "solid",
        "dot": "dot",
        "dash": "dash",
    }


    # ==========================
    # TRACK 1 (PER-CURVE VISUAL SCALE, LIKE TRACK 3)
    # ==========================
    col1 = start_col

    for c in track_config["track1"]:
        x_data = normalize_to_track(
            df[c.name].values,
            xmin=c.xmin,
            xmax=c.xmax,
            track_min=0.0,
            track_max=1.0,
            reverse=getattr(c, "reverse", False)
        )

        fig.add_trace(
            Scatter(
                x=x_data,
                y=depth,
                mode="lines",
                name=c.name,
                line=dict(
                    color=c.color or "green",
                    width=c.width,
                    dash=STYLE_MAP.get(c.style, "solid")
                ),
                customdata=np.stack([df[c.name].values], axis=-1),
                hovertemplate=build_hover_template(c, track_cfg=None, config=config)
            ),
            row=row,
            col=col1
        )

    fig.update_xaxes(
        range=[0, 1],
        title_font=dict(color="black"),
        tickfont=dict(color="black"),
        showgrid=True,
        gridcolor="lightgray",
        gridwidth=1,
        tickmode="array",
        tickvals=[0.0, 0.5, 1.0],
        ticktext=["", "", ""],
        row=row,
        col=col1
    )

    fig.update_yaxes(
        title_text="Depth",
        title_font=dict(color="black"),
        tickfont=dict(color="black"),
        showticklabels=True,
        row=row,
        col=col1
    )

    # ==========================
    # TRACK 2 (LOGARITHMIC)
    # ==========================
    col2 = start_col + 1

    # Tambahkan semua curve di track2
    for c in track_config["track2"]:
        x_data = np.clip(df[c.name].values, c.xmin, c.xmax)
        fig.add_trace(
            Scatter(
                x=x_data,
                y=depth,
                mode="lines",  # Hanya garis, tanpa marker
                name=c.name,
                line=dict(
                    color=c.color or "black",
                    width=c.width or 2,
                    dash=STYLE_MAP.get(c.style, "solid")  # line style
                ),
                customdata=np.stack([df[c.name].values], axis=-1),
                hovertemplate=build_hover_template(c, track_cfg=None, config=config)
            ),
            row=row,
            col=col2
        )

    # --------------------------
    # X-axis log scale
    # --------------------------
    if track_config["track2"]:
        all_xmin = min(c.xmin for c in track_config["track2"])
        all_xmax = max(c.xmax for c in track_config["track2"])
    else:
        all_xmin = 0.1
        all_xmax = 1000.0  # default log scale

    major_ticks, minor_ticks = generate_log_ticks_fixed(all_xmin, all_xmax)

    fig.update_xaxes(
        type="log",
        # title_text="Track 2",
        title_font=dict(color="black"),
        tickvals=major_ticks,
        tickfont=dict(color="black"),
        minor=dict(
            tickvals=minor_ticks,
            showgrid=True,
            gridcolor="#4E4A4A",
            ticklen=5
        ),
        range=[np.log10(all_xmin), np.log10(all_xmax)],
        showgrid=True,
        gridwidth=1,
        gridcolor="#4E4A4A",
        row=row,
        col=col2
    )

    # --------------------------
    # Y-axis (depth reversed)
    # --------------------------
    depth_min = np.min(depth)
    depth_max = np.max(depth)

    major_y, minor_y = generate_depth_ticks(
        depth_min,
        depth_max,
        major_step=100,   # 🔥 besar jarak major
        minor_step=25     # 🔥 jumlah minor (atur di sini)
    )

    fig.update_yaxes(
        tickvals=major_y,
        showticklabels=True,
        tickfont=dict(color="black"),

        showgrid=True,
        gridcolor="#888",

        minor=dict(
            tickvals=minor_y,
            showgrid=True,
            gridcolor="#4E4A4A",
            ticklen=2
        ),

        row=row,
        col=col2
    )
    # --------------------------
    # Legend
    # --------------------------
    fig.update_layout(
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    # ==========================
    # TRACK 3 (CURVES + SHADING)
    # ==========================
    col3 = start_col + 2

    dens_curve = next(
        (c for c in track_config["track3"] if c.name.lower() in ["density", "den", "rhob"]),
        None
    )
    neut_curve = next(
        (c for c in track_config["track3"] if c.name.lower() in ["neutron", "neu", "nphi"]),
        None
    )

    # simpan hasil normalisasi per curve
    normalized_curves = {}

    if dens_curve and neut_curve and track_config.get("enable_shading", True):
        apply_density_neutron_shading(
            fig=fig,
            depth=depth,
            dens_raw=df[dens_curve.name].values,
            neut_raw=df[neut_curve.name].values,
            dens_cfg=dens_curve,
            neut_cfg=neut_curve,
            row=row,
            col=col3,
            green_color="rgba(0,128,0,0.30)",
            yellow_color="rgba(255,215,0,0.30)",
            tolerance=0.01
        )

    # Tambahkan curve biasa
    for c in track_config["track3"]:
        x_data = normalize_to_track(
            df[c.name].values,
            xmin=c.xmin,
            xmax=c.xmax,
            track_min=0.0,
            track_max=1.0,
            reverse=getattr(c, "reverse", False)
        )

        normalized_curves[c.name] = x_data

        fig.add_trace(
            Scatter(
                x=x_data,
                y=depth,
                mode="lines",
                name=c.name,
                line=dict(
                    color=c.color or "green",
                    width=c.width,
                    dash=STYLE_MAP.get(c.style, "solid")
                ),
                customdata=np.stack([df[c.name].values], axis=-1),
                hovertemplate=build_hover_template(c, track_cfg=None, config=config)
            ),
            row=row,
            col=col3
        )

    fig.update_xaxes(
        range=[0, 1],
        showgrid=True,
        gridcolor="lightgray",
        gridwidth=1,
        tickmode="array",
        tickvals=[0.0, 0.5, 1.0],
        ticktext=["", "", ""],
        row=row,
        col=col3
    )

    fig.update_yaxes(
        title_font=dict(color="black"),
        tickfont=dict(color="black"),
        # autorange="reversed",
        showticklabels=True,
        row=row,
        col=col3
    )