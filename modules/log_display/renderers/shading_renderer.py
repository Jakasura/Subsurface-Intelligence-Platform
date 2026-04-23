import numpy as np
import plotly.graph_objects as go
import plotly.colors as pc
import plotly.express as px


PATTERN_MAP = {
    "Solid": "",
    "Dots": ".",
    "Horizontal Lines": "-",
    "Vertical Lines": "|",
    "Cross": "+",
    "Diagonal /": "/",
    "Diagonal \\": "\\",
    "X Cross": "x",
}


# ======================================
# HELPERS
# ======================================

def _clean_xy(x, y):

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    mask = np.isfinite(x) & np.isfinite(y)

    return x[mask], y[mask]


def _rgba(hex_color, opacity):

    r, g, b = pc.hex_to_rgb(hex_color)
    return f"rgba({r},{g},{b},{opacity})"


def _pattern_dict(pattern, color, size, density):

    if pattern == "Solid":
        return None

    return dict(
        shape=PATTERN_MAP.get(pattern, ""),
        fgcolor=color,
        size=size,
        solidity=density,
    )


# ======================================
# BETWEEN TWO CURVES
# ======================================
def shade_between_curves(
    fig,
    depth,
    curve_a,
    curve_b,
    row,
    col,
    color,
    opacity,
    pattern,
    pattern_size,
    pattern_density,
    enable_colorscale=False,
    colorscale=None,
    log_scale=None,
):

    x1 = np.asarray(curve_a)
    x2 = np.asarray(curve_b)
    y = np.asarray(depth)

    mask = np.isfinite(x1) & np.isfinite(x2) & np.isfinite(y)

    if log_scale:
        mask &= (x1 > 0) & (x2 > 0)

    x1 = x1[mask]
    x2 = x2[mask]
    y = y[mask]

    if len(x1) < 2:
        return

    x_poly = np.concatenate([x1, x2[::-1]])
    y_poly = np.concatenate([y, y[::-1]])

    fillpattern = _pattern_dict(pattern, color, pattern_size, pattern_density)

    fig.add_trace(
        go.Scatter(
            x=x_poly,
            y=y_poly,
            fill="toself",
            fillcolor=_rgba(color, opacity),
            fillpattern=fillpattern,
            line=dict(width=0),
            mode="lines",
            hoverinfo="skip",
            showlegend=False,
        ),
        row=row,
        col=col,
    )

# ======================================
# BETWEEN TWO CURVES NEW
# ======================================
def shade_between_curves_new(
    fig,
    depth,
    curve_a,
    curve_b,
    row,
    col,
    color,
    opacity,
    pattern,
    pattern_size,
    pattern_density,
    enable_colorscale=False,
    colorscale=None,
    log_scale=None,
    fill_mode="full",
):
    x1 = np.asarray(curve_a, dtype=float)   # main curve
    x2 = np.asarray(curve_b, dtype=float)   # ref curve
    y = np.asarray(depth, dtype=float)

    mask = np.isfinite(x1) & np.isfinite(x2) & np.isfinite(y)

    if log_scale:
        mask &= (x1 > 0) & (x2 > 0)

    x1 = x1[mask]
    x2 = x2[mask]
    y = y[mask]

    if len(x1) < 2:
        return

    fillpattern = _pattern_dict(pattern, color, pattern_size, pattern_density)

    # =========================================
    # FULL MODE
    # =========================================
    if str(fill_mode).lower() == "full":
        x_poly = np.concatenate([x1, x2[::-1]])
        y_poly = np.concatenate([y, y[::-1]])

        fig.add_trace(
            go.Scatter(
                x=x_poly,
                y=y_poly,
                fill="toself",
                fillcolor=_rgba(color, opacity),
                fillpattern=fillpattern,
                line=dict(width=0),
                mode="lines",
                hoverinfo="skip",
                showlegend=False,
            ),
            row=row,
            col=col,
        )
        return

    # =========================================
    # PARTIAL MODE
    # shade only when main curve is left of ref curve
    # =========================================
    if not enable_colorscale:
        for i in range(len(x1) - 1):
            cond_now = x1[i] < x2[i]
            cond_next = x1[i + 1] < x2[i + 1]

            # hanya fill kalau kedua ujung segmen memenuhi rule
            if not (cond_now and cond_next):
                continue

            fig.add_trace(
                go.Scatter(
                    x=[x1[i], x1[i + 1], x2[i + 1], x2[i]],
                    y=[y[i], y[i + 1], y[i + 1], y[i]],
                    fill="toself",
                    fillcolor=_rgba(color, opacity),
                    fillpattern=fillpattern,
                    line=dict(width=0),
                    mode="lines",
                    hoverinfo="skip",
                    showlegend=False,
                ),
                row=row,
                col=col,
            )
    else:
        cmap = px.colors.get_colorscale(colorscale)
        amplitude = np.abs(x2 - x1)

        amp_min = np.nanmin(amplitude)
        amp_max = np.nanmax(amplitude)

        for i in range(len(x1) - 1):
            cond_now = x1[i] < x2[i]
            cond_next = x1[i + 1] < x2[i + 1]

            if not (cond_now and cond_next):
                continue

            norm = (amplitude[i] - amp_min) / (amp_max - amp_min + 1e-9)
            color_sample = px.colors.sample_colorscale(cmap, norm)[0]

            fillcolor = color_sample.replace("rgb", "rgba").replace(")", f",{opacity})")

            fig.add_trace(
                go.Scatter(
                    x=[x1[i], x1[i + 1], x2[i + 1], x2[i]],
                    y=[y[i], y[i + 1], y[i + 1], y[i]],
                    fill="toself",
                    fillcolor=fillcolor,
                    line=dict(width=0),
                    mode="lines",
                    hoverinfo="skip",
                    showlegend=False,
                ),
                row=row,
                col=col,
            )

        if pattern != "Solid":
            for i in range(len(x1) - 1):
                cond_now = x1[i] < x2[i]
                cond_next = x1[i + 1] < x2[i + 1]

                if not (cond_now and cond_next):
                    continue

                fig.add_trace(
                    go.Scatter(
                        x=[x1[i], x1[i + 1], x2[i + 1], x2[i]],
                        y=[y[i], y[i + 1], y[i + 1], y[i]],
                        fill="toself",
                        fillcolor="rgba(0,0,0,0)",
                        fillpattern=dict(
                            shape=PATTERN_MAP.get(pattern, ""),
                            fgcolor=color,
                            size=pattern_size,
                            solidity=pattern_density,
                        ),
                        line=dict(width=0),
                        mode="lines",
                        hoverinfo="skip",
                        showlegend=False,
                    ),
                    row=row,
                    col=col,
                )

# ======================================
# BASELINE SHADING
# ======================================
def shade_to_baseline(
    fig,
    depth,
    curve,
    baseline,
    row,
    col,
    color,
    opacity,
    pattern,
    pattern_size,
    pattern_density,
    enable_colorscale=False,
    colorscale=None,
    log_scale=None,
):
    x = np.asarray(curve, dtype=float)
    y = np.asarray(depth, dtype=float)

    mask = np.isfinite(x) & np.isfinite(y)

    if log_scale:
        mask &= x > 0

    x = x[mask]
    y = y[mask]

    if len(x) < 2:
        return

    baseline_arr = np.full_like(x, baseline)

    # ==========================
    # NORMAL MODE
    # ==========================

    if not enable_colorscale:

        fillpattern = _pattern_dict(pattern, color, pattern_size, pattern_density)

        fig.add_trace(
            go.Scatter(
                x=np.concatenate([x, baseline_arr[::-1]]),
                y=np.concatenate([y, y[::-1]]),
                fill="toself",
                fillcolor=_rgba(color, opacity),
                fillpattern=fillpattern,
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            ),
            row=row,
            col=col,
        )

    # ==========================
    # COLOR SCALE MODE
    # ==========================

    else:

        cmap = px.colors.get_colorscale(colorscale)

        amplitude = x - baseline

        amp_min = np.nanmin(amplitude)
        amp_max = np.nanmax(amplitude)

        for i in range(len(x)-1):

            norm = (amplitude[i] - amp_min) / (amp_max - amp_min + 1e-9)

            color_sample = px.colors.sample_colorscale(
                cmap,
                norm
            )[0]

            fig.add_trace(
                go.Scatter(
                    x=[
                        x[i],
                        x[i+1],
                        baseline,
                        baseline
                    ],
                    y=[
                        y[i],
                        y[i+1],
                        y[i+1],
                        y[i]
                    ],
                    fill="toself",
                    fillcolor=color_sample.replace(
                        "rgb",
                        "rgba"
                    ).replace(
                        ")",
                        f",{opacity})"
                    ),
                    line=dict(width=0),
                    mode="lines",
                    showlegend=False,
                    hoverinfo="skip",
                ),
                row=row,
                col=col,
            )

        # =====================
        # PATTERN OVERLAY
        # =====================

        if pattern != "Solid":

            fig.add_trace(
                go.Scatter(
                    x=np.concatenate([x, baseline_arr[::-1]]),
                    y=np.concatenate([y, y[::-1]]),
                    fill="toself",
                    fillcolor="rgba(0,0,0,0)",
                    fillpattern=dict(
                        shape=PATTERN_MAP[pattern],
                        fgcolor=color,
                        size=pattern_size,
                        solidity=pattern_density,
                    ),
                    line=dict(width=0),
                    mode="lines",
                    showlegend=False,
                    hoverinfo="skip",
                ),
                row=row,
                col=col,
            )


# ======================================
# TRACK BORDER SHADING
# ======================================
def shade_to_border(
    fig,
    depth,
    curve,
    xmin,
    xmax,
    direction,
    row,
    col,
    color,
    opacity,
    pattern,
    pattern_size,
    pattern_density,
    enable_colorscale=False,
    colorscale=None,
    log_scale=False,
):

    x = np.asarray(curve, dtype=float)
    y = np.asarray(depth, dtype=float)

    mask = np.isfinite(x) & np.isfinite(y)

    if log_scale:
        mask &= x > 0

    x = x[mask]
    y = y[mask]

    if len(x) < 2:
        return

    border = xmin if direction == "left" else xmax

    border_arr = np.full_like(x, border)

    if not enable_colorscale:

        fillpattern = _pattern_dict(pattern, color, pattern_size, pattern_density)

        fig.add_trace(
            go.Scatter(
                x=np.concatenate([x, border_arr[::-1]]),
                y=np.concatenate([y, y[::-1]]),
                fill="toself",
                fillcolor=_rgba(color, opacity),
                fillpattern=fillpattern,
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            ),
            row=row,
            col=col,
        )

    else:

        cmap = px.colors.get_colorscale(colorscale)

        amplitude = np.abs(x-border)

        amp_min = np.nanmin(amplitude)
        amp_max = np.nanmax(amplitude)

        for i in range(len(x)-1):

            norm = (amplitude[i] - amp_min) / (amp_max - amp_min + 1e-9)

            color_sample = px.colors.sample_colorscale(
                cmap,
                norm
            )[0]

            fig.add_trace(
                go.Scatter(
                    x=[
                        x[i],
                        x[i+1],
                        border,
                        border
                    ],
                    y=[
                        y[i],
                        y[i+1],
                        y[i+1],
                        y[i]
                    ],
                    fill="toself",
                    fillcolor=color_sample.replace(
                        "rgb",
                        "rgba"
                    ).replace(
                        ")",
                        f",{opacity})"
                    ),
                    line=dict(width=0),
                    mode="lines",
                    showlegend=False,
                    hoverinfo="skip",
                ),
                row=row,
                col=col,
            )

        if pattern != "Solid":

            fig.add_trace(
                go.Scatter(
                    x=np.concatenate([x, border_arr[::-1]]),
                    y=np.concatenate([y, y[::-1]]),
                    fill="toself",
                    fillcolor="rgba(0,0,0,0.001)",
                    fillpattern=dict(
                        shape=PATTERN_MAP[pattern],
                        fgcolor=color,
                        size=pattern_size,
                        solidity=pattern_density,
                    ),
                    line=dict(width=0),
                    mode="lines",
                    showlegend=False,
                    hoverinfo="skip",
                ),
                row=row,
                col=col,
            )

# ======================================
# BASELINE MULTI SHADING
# ======================================
# ======================================
# BASELINE MULTI SHADING
# ======================================
def shade_to_baseline_multi(
    fig,
    depth,
    curve,
    baseline,
    row,
    col,
    mode="Left",
    color_left="#ffcc00",
    color_right="#a0522d",
    opacity=0.4,
    pattern="Solid",
    pattern_size=6,
    pattern_density=0.4,
    reverse_depth=False,
    normalize=False,

    pattern_left=None,
    pattern_size_left=None,
    pattern_density_left=None,
    opacity_left=None,

    pattern_right=None,
    pattern_size_right=None,
    pattern_density_right=None,
    opacity_right=None,
):
    import numpy as np
    import plotly.graph_objects as go

    y = np.asarray(depth, dtype=float)
    x = np.asarray(curve, dtype=float)
    b = np.asarray(baseline, dtype=float)

    n = min(len(y), len(x), len(b))
    if n < 2:
        return

    y = y[:n]
    x = x[:n]
    b = b[:n]

    mask = np.isfinite(y) & np.isfinite(x) & np.isfinite(b)
    if np.sum(mask) < 2:
        return

    y = y[mask]
    x = x[mask]
    b = b[mask]

    if reverse_depth:
        y = y[::-1]
        x = x[::-1]
        b = b[::-1]

    pattern_left = pattern if pattern_left is None else pattern_left
    pattern_size_left = pattern_size if pattern_size_left is None else pattern_size_left
    pattern_density_left = pattern_density if pattern_density_left is None else pattern_density_left
    opacity_left = opacity if opacity_left is None else opacity_left

    pattern_right = pattern if pattern_right is None else pattern_right
    pattern_size_right = pattern_size if pattern_size_right is None else pattern_size_right
    pattern_density_right = pattern_density if pattern_density_right is None else pattern_density_right
    opacity_right = opacity if opacity_right is None else opacity_right

    def iter_segments(bool_mask):
        idx = np.where(bool_mask)[0]
        if len(idx) == 0:
            return

        start = idx[0]
        prev = idx[0]

        for i in idx[1:]:
            if i != prev + 1:
                yield slice(start, prev + 1)
                start = i
            prev = i

        yield slice(start, prev + 1)

    def add_shade_segment(
        x_seg,
        y_seg,
        b_seg,
        color,
        opacity_value,
        pattern_value,
        pattern_size_value,
        pattern_density_value,
    ):
        if len(x_seg) < 2:
            return

        x_fill = np.concatenate([b_seg, x_seg[::-1]])
        y_fill = np.concatenate([y_seg, y_seg[::-1]])

        fig.add_trace(
            go.Scatter(
                x=x_fill,
                y=y_fill,
                fill="toself",
                fillcolor=_rgba(color, opacity_value),
                fillpattern=_pattern_dict(
                    pattern_value,
                    color,
                    pattern_size_value,
                    pattern_density_value,
                ),
                line=dict(width=0),
                mode="lines",
                hoverinfo="skip",
                showlegend=False,
            ),
            row=row,
            col=col,
        )

    mode_lower = str(mode).strip().lower()

    mask_left = x < b
    mask_right = x > b

    if mode_lower == "left":
        for seg in iter_segments(mask_left):
            add_shade_segment(
                x[seg], y[seg], b[seg],
                color_left,
                opacity_left,
                pattern_left,
                pattern_size_left,
                pattern_density_left,
            )

    elif mode_lower == "right":
        for seg in iter_segments(mask_right):
            add_shade_segment(
                x[seg], y[seg], b[seg],
                color_right,
                opacity_right,
                pattern_right,
                pattern_size_right,
                pattern_density_right,
            )

    elif mode_lower in ["2 side", "2side", "both"]:
        for seg in iter_segments(mask_left):
            add_shade_segment(
                x[seg], y[seg], b[seg],
                color_left,
                opacity_left,
                pattern_left,
                pattern_size_left,
                pattern_density_left,
            )

        for seg in iter_segments(mask_right):
            add_shade_segment(
                x[seg], y[seg], b[seg],
                color_right,
                opacity_right,
                pattern_right,
                pattern_size_right,
                pattern_density_right,
            )

    else:
        for seg in iter_segments(mask_left):
            add_shade_segment(
                x[seg], y[seg], b[seg],
                color_left,
                opacity_left,
                pattern_left,
                pattern_size_left,
                pattern_density_left,
            )
        

# ======================================
# SHADING DISPATCHER
# ======================================
def apply_curve_shading(
    fig,
    shading_type,
    depth,
    row,
    col,
    curve=None,
    curve_a=None,
    curve_b=None,
    baseline=None,
    xmin=None,
    xmax=None,
    direction="left",
    color="#888888",
    opacity=0.3,
    pattern="Solid",
    pattern_size=6,
    pattern_density=0.4,
    enable_colorscale=False,
    colorscale=None,
    log_scale=False,
    fill_mode="full",

    # baseline_multi
    color_single="#888888",
    color_left="#ff0000",
    color_right="#00ff00",
    baseline_mode="Left",

    pattern_left=None,
    pattern_size_left=None,
    pattern_density_left=None,
    opacity_left=None,

    pattern_right=None,
    pattern_size_right=None,
    pattern_density_right=None,
    opacity_right=None,
):
    if shading_type == "between_curves":
        shade_between_curves_new(
            fig,
            depth,
            curve_a,
            curve_b,
            row,
            col,
            color,
            opacity,
            pattern,
            pattern_size,
            pattern_density,
            enable_colorscale,
            colorscale,
            log_scale,
            fill_mode
        )

    elif shading_type == "baseline":
        shade_to_baseline(
            fig,
            depth,
            curve,
            baseline,
            row,
            col,
            color,
            opacity,
            pattern,
            pattern_size,
            pattern_density,
            enable_colorscale,
            colorscale,
            log_scale
        )

    elif shading_type == "track_border":
        shade_to_border(
            fig,
            depth,
            curve,
            xmin,
            xmax,
            direction,
            row,
            col,
            color,
            opacity,
            pattern,
            pattern_size,
            pattern_density,
            enable_colorscale,
            colorscale,
            log_scale
        )

    elif shading_type == "baseline_multi":
        if baseline is None:
            baseline = 0.0

        shade_to_baseline_multi(
            fig=fig,
            depth=depth,
            curve=curve,
            baseline=baseline,
            row=row,
            col=col,
            mode=baseline_mode,
            color_left=color_left or "#ff0000",
            color_right=color_right or "#00ff00",
            opacity=opacity,
            pattern=pattern,
            pattern_size=pattern_size,
            pattern_density=pattern_density,
            reverse_depth=False,
            normalize=False,

            pattern_left=pattern_left,
            pattern_size_left=pattern_size_left,
            pattern_density_left=pattern_density_left,
            opacity_left=opacity_left,

            pattern_right=pattern_right,
            pattern_size_right=pattern_size_right,
            pattern_density_right=pattern_density_right,
            opacity_right=opacity_right,
        )