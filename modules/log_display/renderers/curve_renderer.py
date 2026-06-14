import numpy as np
import plotly.graph_objects as go
from modules.log_display.renderers.shading_renderer import apply_curve_shading
from modules.log_display.renderers.zone_renderer import render_zones
from modules.log_display.utils.color_utils import hex_to_rgba as safe_hex_to_rgba
from utils.state_manager import get_masked_df




def normalize_to_track(x, xmin, xmax, track_min=0.0, track_max=1.0, reverse=False):
    x = np.asarray(x, dtype=float)
    x = np.clip(x, xmin, xmax)

    if xmax == xmin:
        return np.full_like(x, track_min, dtype=float)

    x_norm = (x - xmin) / (xmax - xmin)

    if reverse:
        x_norm = 1.0 - x_norm

    return track_min + x_norm * (track_max - track_min)


def generate_log_ticks_fixed(xmin, xmax):
    major, minor = [], []
    xmin, xmax = float(xmin), float(xmax)

    if xmin <= 0:
        xmin = 1e-6

    pmin = int(np.floor(np.log10(xmin)))
    pmax = int(np.ceil(np.log10(xmax)))

    for p in range(pmin, pmax + 1):
        decade = 10 ** p
        for i in range(1, 10):
            val = decade * i
            if xmin <= val <= xmax:
                if i == 1:
                    major.append(val)
                else:
                    minor.append(val)

    if xmax not in major:
        major.append(xmax)

    return major, minor


LABEL_MAP = {
    "top": "top center",
    "bottom": "bottom center",
    "left": "middle left",
    "right": "middle right",
    "center": "middle center"
}


def _safe_float(v, default=0.0):
    try:
        if v is None or v == "":
            return float(default)
        return float(v)
    except Exception:
        return float(default)


def render_curves(
    fig,
    track,
    df,
    depth,
    row,
    col,
    config,
    window_enabled=False,
    window_size=None,
    axis_color="white",
    grid_color_major="rgba(0,0,0,0.15)",
):
    """
    Render semua curve di satu track.
    - linear: per-curve visual x-axis (normalized to 0..1)
    - log: pakai x-axis asli track
    """
    processed_shading_pairs = set()
    if not track.curves or df is None or len(df) == 0:
        return

    # =========================================
    # Pakai data yang SUDAH dikirim dari builder
    # Jangan slicing lagi di sini
    # =========================================
    depth_window = np.asarray(depth, dtype=float)
    df_raw = get_masked_df()
    df = df_raw.copy()
    df_window = df

    if len(depth_window) == 0:
        return

    track_xmin, track_xmax = [], []
    visual_curve_map = {}

    scale_type = str(getattr(track, "scale_type", "linear")).lower().strip()
    use_per_curve_visual_scale = (scale_type == "linear")

    # =========================================
    # CURVE LOOP
    # =========================================
    for curve in track.curves:
        if curve.name not in df_window.columns:
            continue

        raw_x = df_window[curve.name].astype(float).values
        y_data = np.asarray(depth_window, dtype=float)

        n = min(len(raw_x), len(y_data))
        if n == 0:
            continue

        raw_x = raw_x[:n]
        y_data = y_data[:n]

        mask_valid = np.isfinite(raw_x) & np.isfinite(y_data)
        if not np.any(mask_valid):
            continue

        raw_x = raw_x[mask_valid]
        y_data = y_data[mask_valid]

        xmin = _safe_float(getattr(curve, "xmin", np.nanmin(raw_x)), np.nanmin(raw_x))
        xmax = _safe_float(getattr(curve, "xmax", np.nanmax(raw_x)), np.nanmax(raw_x))

        if xmax <= xmin:
            xmax = xmin + 1e-6

        reverse = bool(getattr(curve, "reverse", False))

        # ===== Mode =====
        mode_parts = []
        if getattr(curve, "line_enabled", True):
            mode_parts.append("lines")
        if getattr(curve, "marker_enabled", False):
            mode_parts.append("markers")
        mode = "+".join(mode_parts) if mode_parts else "lines"

        # ===== Marker =====
        marker_conf = None
        if getattr(curve, "marker_enabled", False):
            marker_conf = dict(
                symbol=getattr(curve, "marker_symbol", "circle"),
                color=getattr(curve, "marker_color", curve.color),
                size=getattr(curve, "marker_size", 6)
            )

        # ===== Label =====
        text_data = None
        text_position = "top center"
        text_font = dict(color="#000000", size=12)

        if getattr(curve, "label_enabled", False):
            mode += "+text"
            step = max(1, int(getattr(curve, "label_step", 10)))
            precision = int(getattr(curve, "label_precision", 2))
            mask = np.arange(len(raw_x)) % step == 0
            text_data = [f"{val:.{precision}f}" if m else "" for val, m in zip(raw_x, mask)]
            text_position = LABEL_MAP.get(getattr(curve, "label_position", "top"), "top center")
            text_font = dict(
                color=getattr(curve, "label_color", "#000000"),
                size=getattr(curve, "label_size", 12)
            )

        # =========================================
        # X DATA
        # =========================================
        if use_per_curve_visual_scale:
            # Linear: masing-masing curve punya visual axis sendiri
            x_plot = normalize_to_track(
                raw_x,
                xmin=xmin,
                xmax=xmax,
                track_min=0.0,
                track_max=1.0,
                reverse=reverse
            )
        else:
            # Log: pakai x asli
            x_plot = np.clip(raw_x, xmin, xmax)
            if reverse:
                x_plot = xmax - (x_plot - xmin)

        visual_curve_map[curve.name] = x_plot

        # =========================================
        # HOVER LOGIC (NEW)
        # =========================================
        precision = (
            curve.hover_precision
            or track.hover_precision
            or config.hover_precision
        )

        show_units = (
            track.show_units
            if track.show_units is not None
            else config.hover_show_units
        )

        unit = f" {curve.unit}" if (curve.unit and show_units) else ""
        depth_unit = f" {config.depth_unit}" if getattr(config, "depth_unit", "") else ""
        print("CURVE:", curve.name, "UNIT:", curve.unit)

        # 🔥 HANDLE hover enable / disable
        if not curve.hover_enabled:
            hovertemplate = None
        else:
            hovertemplate = (
                f"<b>%{{fullData.name}}</b><br>"
                f"Value: %{{customdata[0]:.{precision}f}}{unit}"
                "<extra></extra>"
            )
        fig.add_trace(
            go.Scatter(
                x=x_plot,
                y=y_data,
                name=curve.name,
                mode=mode,
                marker=marker_conf,
                text=text_data if getattr(curve, "label_enabled", False) else None,
                textposition=text_position if getattr(curve, "label_enabled", False) else None,
                textfont=text_font if getattr(curve, "label_enabled", False) else None,
                showlegend=False,
                customdata=np.stack([raw_x], axis=-1),
                hovertemplate=hovertemplate,
                line=dict(
                    color=curve.color,
                    width=curve.width,
                    dash=curve.style
                ),
                connectgaps=False
            ),
            row=row,
            col=col
        )

        track_xmin.append(xmin)
        track_xmax.append(xmax)

        # =========================================
        # SHADING
        # =========================================
        if getattr(curve, "shading", None) and curve.shading.enabled:
            sh = curve.shading

            if sh.type == "baseline":
                baseline = sh.baseline if sh.baseline is not None else 0.0

                if use_per_curve_visual_scale:
                    baseline_visual = normalize_to_track(
                        np.full_like(raw_x, baseline, dtype=float),
                        xmin=xmin,
                        xmax=xmax,
                        track_min=0.0,
                        track_max=1.0,
                        reverse=reverse
                    )

                    apply_curve_shading(
                        fig=fig,
                        shading_type="baseline",
                        depth=y_data,
                        row=row,
                        col=col,
                        curve=x_plot,
                        baseline=baseline_visual,
                        color=sh.color,
                        opacity=sh.opacity,
                        pattern=sh.pattern,
                        pattern_size=sh.pattern_size,
                        pattern_density=sh.pattern_density,
                        enable_colorscale=sh.enable_colorscale,
                        colorscale=sh.colorscale,
                        log_scale=False
                    )
                else:
                    baseline_log = np.clip(
                        np.full_like(raw_x, baseline, dtype=float),
                        max(xmin, 1e-6),
                        xmax
                    )

                    if reverse:
                        baseline_log = xmax - (baseline_log - xmin)

                    apply_curve_shading(
                        fig=fig,
                        shading_type="baseline",
                        depth=y_data,
                        row=row,
                        col=col,
                        curve=x_plot,
                        baseline=baseline_log,
                        color=sh.color,
                        opacity=sh.opacity,
                        pattern=sh.pattern,
                        pattern_size=sh.pattern_size,
                        pattern_density=sh.pattern_density,
                        enable_colorscale=sh.enable_colorscale,
                        colorscale=sh.colorscale,
                        log_scale=True
                    )
                    
            # Baseline Multi
            elif sh.type == "baseline_multi":
                baseline = sh.baseline if sh.baseline is not None else 0.0

                if use_per_curve_visual_scale:
                    baseline_visual = normalize_to_track(
                        np.full_like(raw_x, baseline, dtype=float),
                        xmin=xmin,
                        xmax=xmax,
                        track_min=0.0,
                        track_max=1.0,
                        reverse=reverse
                    )
                    baseline_for_shading = baseline_visual
                    curve_for_shading = x_plot
                    log_scale_flag = False

                else:
                    baseline_log = np.clip(
                        np.full_like(raw_x, baseline, dtype=float),
                        max(xmin, 1e-6),
                        xmax
                    )

                    if reverse:
                        baseline_log = xmax - (baseline_log - xmin)

                    baseline_for_shading = baseline_log
                    curve_for_shading = x_plot
                    log_scale_flag = True

                apply_curve_shading(
                    fig=fig,
                    shading_type="baseline_multi",
                    depth=y_data,
                    curve=curve_for_shading,
                    baseline=baseline_for_shading,
                    row=row,
                    col=col,

                    baseline_mode=getattr(sh, "baseline_mode", "Left"),

                    color_left=getattr(sh, "color_left", "#ff0000") or "#ff0000",
                    color_right=getattr(sh, "color_right", "#00ff00") or "#00ff00",
                    color_single=getattr(sh, "color_single", "#888888") or "#888888",

                    opacity=sh.opacity,
                    pattern=sh.pattern,
                    pattern_size=sh.pattern_size,
                    pattern_density=sh.pattern_density,

                    opacity_left=getattr(sh, "opacity_left", None),
                    pattern_left=getattr(sh, "pattern_left", None),
                    pattern_size_left=getattr(sh, "pattern_size_left", None),
                    pattern_density_left=getattr(sh, "pattern_density_left", None),

                    opacity_right=getattr(sh, "opacity_right", None),
                    pattern_right=getattr(sh, "pattern_right", None),
                    pattern_size_right=getattr(sh, "pattern_size_right", None),
                    pattern_density_right=getattr(sh, "pattern_density_right", None),

                    log_scale=log_scale_flag,
                )


            elif sh.type == "between_curves" and len(sh.curves) == 2:
                curve_a_name = sh.curves[0]
                curve_b_name = sh.curves[1]
                print("SHADING CALL", curve.name, curve_a_name, curve_b_name, getattr(sh, "fill_mode", "full"))
                if curve_a_name in df_window.columns and curve_b_name in df_window.columns:
                    curve_a_cfg = next((c for c in track.curves if c.name == curve_a_name), None)
                    curve_b_cfg = next((c for c in track.curves if c.name == curve_b_name), None)

                    if curve_a_cfg is not None and curve_b_cfg is not None:
                        curve_a_raw = df_window[curve_a_name].astype(float).values
                        curve_b_raw = df_window[curve_b_name].astype(float).values
                        depth_raw = np.asarray(depth_window, dtype=float)

                        n_pair = min(len(curve_a_raw), len(curve_b_raw), len(depth_raw))
                        if n_pair < 2:
                            continue

                        curve_a_raw = curve_a_raw[:n_pair]
                        curve_b_raw = curve_b_raw[:n_pair]
                        depth_pair = depth_raw[:n_pair]

                        pair_mask = (
                            np.isfinite(curve_a_raw) &
                            np.isfinite(curve_b_raw) &
                            np.isfinite(depth_pair)
                        )

                        if not np.any(pair_mask):
                            continue

                        curve_a_raw = curve_a_raw[pair_mask]
                        curve_b_raw = curve_b_raw[pair_mask]
                        depth_pair = depth_pair[pair_mask]

                        if len(curve_a_raw) < 2:
                            continue
                        # pair_key = (curve_a_name, curve_b_name, getattr(sh, "fill_mode", "full"))
                        pair_key = (curve_a_name, curve_b_name, getattr(sh, "fill_mode", "full"))
                        if pair_key in processed_shading_pairs:
                            continue
                        processed_shading_pairs.add(pair_key)
                        print("PAIR KEY:", pair_key)
                        print("PROCESSED:", processed_shading_pairs)
                        if use_per_curve_visual_scale:
                            curve_a_plot = normalize_to_track(
                                curve_a_raw,
                                xmin=_safe_float(getattr(curve_a_cfg, "xmin", np.nanmin(curve_a_raw)), np.nanmin(curve_a_raw)),
                                xmax=_safe_float(getattr(curve_a_cfg, "xmax", np.nanmax(curve_a_raw)), np.nanmax(curve_a_raw)),
                                track_min=0.0,
                                track_max=1.0,
                                reverse=getattr(curve_a_cfg, "reverse", False)
                            )

                            curve_b_plot = normalize_to_track(
                                curve_b_raw,
                                xmin=_safe_float(getattr(curve_b_cfg, "xmin", np.nanmin(curve_b_raw)), np.nanmin(curve_b_raw)),
                                xmax=_safe_float(getattr(curve_b_cfg, "xmax", np.nanmax(curve_b_raw)), np.nanmax(curve_b_raw)),
                                track_min=0.0,
                                track_max=1.0,
                                reverse=getattr(curve_b_cfg, "reverse", False)
                            )
                            apply_curve_shading(
                                fig=fig,
                                shading_type="between_curves",
                                depth=depth_pair,
                                row=row,
                                col=col,
                                curve_a=curve_a_plot,
                                curve_b=curve_b_plot,
                                color=sh.color,
                                opacity=sh.opacity,
                                pattern=sh.pattern,
                                pattern_size=sh.pattern_size,
                                pattern_density=sh.pattern_density,
                                enable_colorscale=sh.enable_colorscale,
                                colorscale=sh.colorscale,
                                fill_mode=getattr(sh, "fill_mode", "full"),
                                log_scale=False
                            )
                            
                        else:
                            curve_a_plot = np.clip(
                                curve_a_raw,
                                _safe_float(getattr(curve_a_cfg, "xmin", np.nanmin(curve_a_raw)), np.nanmin(curve_a_raw)),
                                _safe_float(getattr(curve_a_cfg, "xmax", np.nanmax(curve_a_raw)), np.nanmax(curve_a_raw))
                            )
                            curve_b_plot = np.clip(
                                curve_b_raw,
                                _safe_float(getattr(curve_b_cfg, "xmin", np.nanmin(curve_b_raw)), np.nanmin(curve_b_raw)),
                                _safe_float(getattr(curve_b_cfg, "xmax", np.nanmax(curve_b_raw)), np.nanmax(curve_b_raw))
                            )

                            if getattr(curve_a_cfg, "reverse", False):
                                a_min = _safe_float(getattr(curve_a_cfg, "xmin", np.nanmin(curve_a_raw)), np.nanmin(curve_a_raw))
                                a_max = _safe_float(getattr(curve_a_cfg, "xmax", np.nanmax(curve_a_raw)), np.nanmax(curve_a_raw))
                                curve_a_plot = a_max - (curve_a_plot - a_min)

                            if getattr(curve_b_cfg, "reverse", False):
                                b_min = _safe_float(getattr(curve_b_cfg, "xmin", np.nanmin(curve_b_raw)), np.nanmin(curve_b_raw))
                                b_max = _safe_float(getattr(curve_b_cfg, "xmax", np.nanmax(curve_b_raw)), np.nanmax(curve_b_raw))
                                curve_b_plot = b_max - (curve_b_plot - b_min)

                            apply_curve_shading(
                                fig=fig,
                                shading_type="between_curves",
                                depth=depth_pair,
                                row=row,
                                col=col,
                                curve_a=curve_a_plot,
                                curve_b=curve_b_plot,
                                color=sh.color,
                                opacity=sh.opacity,
                                pattern=sh.pattern,
                                pattern_size=sh.pattern_size,
                                pattern_density=sh.pattern_density,
                                enable_colorscale=sh.enable_colorscale,
                                colorscale=sh.colorscale,
                                fill_mode=getattr(sh, "fill_mode", "full"),
                                log_scale=True
                            )

            elif sh.type == "track_border":
                direction = getattr(sh, "direction", "left")

                if use_per_curve_visual_scale:
                    apply_curve_shading(
                        fig=fig,
                        shading_type="track_border",
                        depth=y_data,
                        row=row,
                        col=col,
                        curve=x_plot,
                        xmin=0.0,
                        xmax=1.0,
                        direction=direction,
                        color=sh.color,
                        opacity=sh.opacity,
                        pattern=sh.pattern,
                        pattern_size=sh.pattern_size,
                        pattern_density=sh.pattern_density,
                        enable_colorscale=sh.enable_colorscale,
                        colorscale=sh.colorscale,
                        log_scale=False
                    )
                else:
                    apply_curve_shading(
                        fig=fig,
                        shading_type="track_border",
                        depth=y_data,
                        row=row,
                        col=col,
                        curve=x_plot,
                        xmin=0.0,
                        xmax=1.0,
                        direction=direction,
                        color=sh.color,
                        opacity=sh.opacity,
                        pattern=sh.pattern,
                        pattern_size=sh.pattern_size,
                        pattern_density=sh.pattern_density,
                        enable_colorscale=sh.enable_colorscale,
                        colorscale=sh.colorscale,
                        log_scale=True
                    )

    # =========================================
    # ZONES
    # =========================================
    if getattr(track, "zones", None):
        render_zones(
            fig=fig,
            zones=[{
                "top": z.top,
                "bottom": z.bottom,
                "label": z.name,
                "color": z.color,
                "alpha": 0.2
            } for z in track.zones],
            track_row=row,
            track_col=col
        )

    if not track_xmin:
        return

    xmin_final = min(track_xmin)
    xmax_final = max(track_xmax)

    # =========================================
    # AXIS
    # =========================================
    if scale_type == "log":
        xmin_safe = max(xmin_final, 1e-6)
        xmax_safe = max(xmax_final, xmin_safe * 1.01)

        major_ticks, minor_ticks = generate_log_ticks_fixed(xmin_safe, xmax_safe)

        fig.update_xaxes(
            type="log",
            range=[np.log10(xmin_safe), np.log10(xmax_safe)],
            tickmode="array",
            tickvals=major_ticks,
            ticktext=[f"{v:g}" for v in major_ticks],
            showgrid=True,
            gridcolor=grid_color_major,
            linecolor=axis_color,
            tickfont=dict(color="white") ,
            autorange=False,
            fixedrange=False,
            row=row,
            col=col,
        )

        try:
            fig.update_xaxes(
                minor=dict(
                    tickvals=minor_ticks,
                    showgrid=True,
                    gridcolor="#504E4E",
                    ticklen=4
                ),
                row=row,
                col=col
            )
        except Exception:
            pass
    else:
        # Linear: axis visual tetap 0..1
        fig.update_xaxes(
            type="linear",
            range=[0.0, 1.0],
            tickmode="array",
            tickvals=[0.0, 0.5, 1.0],
            ticktext=["", "", ""],
            showgrid=True,
            gridcolor=grid_color_major,
            linecolor=axis_color,
            tickfont=dict(color=axis_color),
            autorange=False,
            fixedrange=False,
            row=row,
            col=col,
        )