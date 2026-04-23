from typing import Dict, Any, List
import streamlit as st
from .config_models import (
    LogDisplayConfig,
    TrackConfig,
    CurveConfig,
    ShadingConfig,
    ZoneConfig,
    ImageLogTrackConfig
)
from utils.state_manager import get_meta, get_unit_flexible

# =========================================================
# MAIN ENTRY POINT
# =========================================================
def build_config_from_ui(ui_state: Dict[str, Any], df) -> LogDisplayConfig:
    raw_depth = df.index.tolist()

    window_enabled = bool(ui_state.get("window_enabled", False))
    window_size = ui_state.get("window_size", None)
    window_top = ui_state.get("window_top", None)

    full_depth_min = float(min(raw_depth)) if raw_depth else None
    full_depth_max = float(max(raw_depth)) if raw_depth else None

    tracks_data = ui_state.get("tracks_ui", [])
    tracks: List[TrackConfig] = []

    # ambil dari triple combo kalau ada
    tc = ui_state.get("triple_combo_track", {})
    hover_sync = tc.get("sync_hover", ui_state.get("sync_hover_global", False))

    for track_data in tracks_data:
        track = _build_track(track_data, las=ui_state.get("las"), ui_state=ui_state)
        tracks.append(track)

    for track in tracks:

        if not track or getattr(track, "type", "none") == "none":
            continue

    # =========================================================
    # DEPTH UNIT EXTRACTION (FIX)
    # =========================================================
    las = ui_state.get("las")

    curve_unit_map = get_meta("curve_unit_map", {})

    # ambil nama depth column dari state
    depth_col = get_meta("depth_column", "DEPTH")

    def normalize(name: str) -> str:
        return name.strip().lower().replace(".", "").replace("_", "")

    depth_unit = ""

    depth_col_clean = normalize(depth_col)

    # =====================================
    # 1. FROM curve_unit_map (FLEX MATCH)
    # =====================================
    DEPTH_ALIASES = [
        "dept", "depth", "md", "tvd", "tvdss",
        "hd", "holedepth", "measureddepth", "bitdepth"
    ]

    for k, v in curve_unit_map.items():
        k_clean = normalize(k)

        # exact match
        if k_clean == depth_col_clean:
            depth_unit = v
            break

        # alias match 🔥
        if k_clean in DEPTH_ALIASES and depth_col_clean in DEPTH_ALIASES:
            depth_unit = v
            break

    # =====================================
    # 2. FROM LAS CURVES (SUPER FLEX)
    # =====================================
    if not depth_unit and las is not None:

        for c in getattr(las, "curves", []):

            mnemonic_raw = c.mnemonic
            mnemonic = normalize(mnemonic_raw)

            # exact match
            if mnemonic == depth_col_clean:
                depth_unit = (
                    getattr(c, "unit", "")
                    or getattr(c, "UOM", "")
                    or getattr(c, "UNIT", "")
                )
                break

            # alias match
            if (
                mnemonic in DEPTH_ALIASES and
                depth_col_clean in DEPTH_ALIASES
            ):
                depth_unit = (
                    getattr(c, "unit", "")
                    or getattr(c, "UOM", "")
                    or getattr(c, "UNIT", "")
                )
                break

            # partial match (🔥 penting buat kasus Depth.m, HD, dll)
            if depth_col_clean in mnemonic or mnemonic in depth_col_clean:
                depth_unit = (
                    getattr(c, "unit", "")
                    or getattr(c, "UOM", "")
                    or getattr(c, "UNIT", "")
                )
                break

    # =====================================
    # 3. FINAL FALLBACK (WELL SECTION)
    # =====================================
    if not depth_unit and las is not None:
        try:
            for key in ["DEPT", "DEPTH", "MD"]:
                item = getattr(las.well, key, None)
                if item:
                    depth_unit = (
                        getattr(item, "unit", "")
                        or getattr(item, "UOM", "")
                        or getattr(item, "UNIT", "")
                    )
                    if depth_unit:
                        break
        except Exception:
            pass

    if las:
        print("LAS curves:")
        for c in las.curves:
            print(f" - {c.mnemonic} ({getattr(c, 'unit', '')})")

    config = LogDisplayConfig(
        depth=raw_depth,   # selalu full depth
        tracks=tracks,
        las=ui_state.get("las"),
        depth_unit=depth_unit,
        
        theme=ui_state.get("theme") or "light",
        depth_label=ui_state.get("depth_label", "Depth"),
        reverse_depth=ui_state.get("reverse_depth", True),
        hover_sync=hover_sync,
        hover_show_units=ui_state.get("hover_show_units", True),
        hover_precision=ui_state.get("hover_precision", 3),

        company=ui_state.get("company", ""),
        field=ui_state.get("field", ""),
        well=ui_state.get("well", ""),
        date=ui_state.get("date", ""),

        row_heights=ui_state.get("row_heights", [0.06, 0.12, 0.82]),
        horizontal_spacing=ui_state.get("horizontal_spacing", 0.02),
        vertical_spacing=ui_state.get("vertical_spacing", 0.02),

        full_depth_min=full_depth_min,
        full_depth_max=full_depth_max,
        view_depth_min=full_depth_min,
        view_depth_max=full_depth_max,

        window_enabled=window_enabled,
        window_size=float(window_size) if window_size is not None else None,
        window_top=float(window_top) if window_top is not None else None,
    )

    return config

# =========================================================
# TRACK BUILDER
# =========================================================
def _build_track(track_data: Dict[str, Any], las=None, ui_state=None) -> TrackConfig:

    track_type = track_data.get("type", "curve").lower()

    # 🔥 GUARD NONE TRACK
    if track_type == "none":
        return TrackConfig(
            name=track_data.get("name", "Empty Track"),
            type="none"
        )

    track_type = track_data.get("type", "curve").lower()
    width_mode = track_data.get("width_mode", "auto")
    TYPE_MAP = {
        "To Baseline": "baseline",
        "Between Two Curves": "between_curves",
        "To Baseline Multi": "baseline_multi",
        "To Track Border": "track_border",
        "baseline": "baseline",
        "between_curves": "between_curves",
        "baseline_multi": "baseline_multi",
        "track_border": "track_border",
    }

    if track_type == "curve":

        curves = []
        shading_layers = []

        for c in track_data.get("curves", []):

            shading_data = c.get("shading")
            shading = None

            if shading_data and shading_data.get("enabled", False):

                curves_ref = [
                    x for x in [
                        shading_data.get("main_curve"),
                        shading_data.get("ref_curve")
                    ] if x
                ]

                if not curves_ref:
                    curves_ref = [c.get("name")]

                shading = ShadingConfig(
                    enabled=True,
                    type=TYPE_MAP.get(shading_data.get("type"), "baseline"),
                    curves=curves_ref,

                    baseline=shading_data.get("baseline"),
                    xmin=shading_data.get("xmin"),
                    xmax=shading_data.get("xmax"),

                    color=shading_data.get("color", shading_data.get("color_single", "#888888")),
                    opacity=shading_data.get("opacity", 0.3),

                    pattern=shading_data.get("pattern", "Solid"),
                    pattern_size=shading_data.get("pattern_size", 6),
                    pattern_density=shading_data.get("pattern_density", 0.4),

                    enable_colorscale=shading_data.get("enable_colorscale", False),
                    colorscale=shading_data.get("colorscale"),

                    fill_mode=shading_data.get("fill_mode", "Full").lower(),
                    direction=shading_data.get("direction", "left"),

                    baseline_mode=shading_data.get("baseline_multi", "Left"),

                    color_single=shading_data.get("color_single", "#888888"),
                    color_left=shading_data.get("color_left"),
                    color_right=shading_data.get("color_right"),

                    pattern_left=shading_data.get("pattern_left"),
                    pattern_size_left=shading_data.get("pattern_size_left"),
                    pattern_density_left=shading_data.get("pattern_density_left"),
                    opacity_left=shading_data.get("opacity_left"),

                    pattern_right=shading_data.get("pattern_right"),
                    pattern_size_right=shading_data.get("pattern_size_right"),
                    pattern_density_right=shading_data.get("pattern_density_right"),
                    opacity_right=shading_data.get("opacity_right"),
                )

                shading_layers.append(shading)

            curve_name = c.get("name", "Unnamed Curve")
            # fallback ambil dari LAS
            def get_curve_unit(las, curve_name):
                if las is None:
                    return ""

                curve_name_clean = curve_name.strip().upper()

                for c in las.curves:
                    mnemonic_clean = c.mnemonic.strip().upper()

                    if mnemonic_clean == curve_name_clean:
                        return (
                            getattr(c, "unit", "")
                            or getattr(c, "UOM", "")
                            or getattr(c, "UNIT", "")
                        )

                return ""

            unit = c.get("unit")
            if not unit or str(unit).strip() == "":
                unit = ""

                unit = get_unit_flexible(curve_name)

            curves.append(
                CurveConfig(

                    name=curve_name,
                    unit=unit,

                    xmin=c.get("xmin"),
                    xmax=c.get("xmax"),

                    scale_type=c.get("scale_type", "linear"),
                    reverse=c.get("reverse", False),

                    line_enabled=c.get("line_enabled", True),
                    color=c.get("color"),
                    style=c.get("style", "solid"),
                    width=c.get("width", 1.5),

                    marker_enabled=c.get("marker_enabled", False),
                    marker_symbol=c.get("marker_symbol", "circle"),
                    marker_color=c.get("marker_color", "#22d3ee"),
                    marker_size=c.get("marker_size", 6),

                    label_enabled=c.get("label_enabled", False),
                    label_size=c.get("label_size", 12),
                    label_precision=c.get("label_precision", 2),
                    label_color=c.get("label_color", "#000000"),
                    label_position=c.get("label_position", "top"),
                    label_step=c.get("label_step", 50),

                    shading=shading
                )
            )

        zones = [
            ZoneConfig(
                name=z.get("label") or z.get("name") or "Zone",
                top=z.get("top"),
                bottom=z.get("bottom"),
                color=z.get("color", "#dddddd"),
            )
            for z in track_data.get("zones", [])
        ]

        return TrackConfig(
            name=track_data.get("name", "Track"),  # fallback default tanpa t
            type="curve",
            curves=curves,
            scale_type=track_data.get("scale_type", "linear"),
            shading=shading_layers[0] if shading_layers else None,
            zones=zones,
            header_color=track_data.get("header_color", "#000000"),
            header_size=track_data.get("header_size", 12),
        )

    elif track_type == "lithology":
        lith_cfg = track_data.get("lithology", {})
        lith_mode = track_data.get("lithology_mode", "calculated").lower()

        if lith_mode == "calculated":
            required = ["rhob_col", "nphi_col", "gr_col"]
            missing = [k for k in required if not lith_cfg.get(k)]
            if missing:
                raise ValueError(f"Lithology track missing required fields: {missing}")

            return TrackConfig(
                name=track_data.get("name", "Lithology"),
                type="lithology",
                lithology_mode="calculated",
                depth_col=lith_cfg.get("depth_col"),
                rhob_col=lith_cfg.get("rhob_col"),
                nphi_col=lith_cfg.get("nphi_col"),
                gr_col=lith_cfg.get("gr_col"),
                dt_col=lith_cfg.get("dt_col"),
                rt_col=lith_cfg.get("rt_col"),
                fluid_density=lith_cfg.get("fluid_density", 1.0),
                gr_clean=lith_cfg.get("gr_clean", 30.0),
                gr_shale=lith_cfg.get("gr_shale", 120.0),
                smoothing_window=lith_cfg.get("smoothing_window", 5),
                classification_mode=lith_cfg.get("classification_mode", "enhanced"),
                header_color=track_data.get("header_color", "#000000"),
                header_size=track_data.get("header_size", 12),
                window_enabled=track_data.get("window_enabled", False),
                window_top=track_data.get("window_top", None),
                window_size=track_data.get("window_size", None),
            )

        else:  # manual
            return TrackConfig(
                name=track_data.get("name", "Lithology"),
                type="lithology",
                lithology_mode="manual",
                header_color=track_data.get("header_color", "#000000"),
                header_size=track_data.get("header_size", 12),
                window_enabled=track_data.get("window_enabled", False),
                window_top=track_data.get("window_top", None),
                window_size=track_data.get("window_size", None),
            )
        
    elif track_type == "triple_combo":

        triple_cfg = track_data.get("triple_combo", {})

        def build_curves(curves_data):
            curves = []
            for c in curves_data:
                if isinstance(c, dict):
                    # build CurveConfig dari dict (UI state lama)
                    curves.append(
                        CurveConfig(
                            name=c.get("name"),
                            unit=c.get("unit", ""),
                            xmin=c.get("xmin"),
                            xmax=c.get("xmax"),
                            color=c.get("color"),
                            width=c.get("width", 1.5),
                            style=c.get("style","solid").lower(),
                            scale_type=c.get("scale_type","linear"),
                            reverse=c.get("reverse",False),
                        )
                    )
                elif isinstance(c, CurveConfig):
                    # langsung pakai CurveConfig
                    curves.append(c)
                else:
                    raise ValueError(f"Unknown curve type: {type(c)}")
            return curves

        return TrackConfig(
            name=track_data.get("name", "Triple Combo"),
            type="triple_combo",
            track1_curves=build_curves(triple_cfg.get("track1", [])),
            track2_curves=build_curves(triple_cfg.get("track2", [])),
            track3_curves=build_curves(triple_cfg.get("track3", [])),

            header_color=track_data.get("header_color", "#000000"),
            header_size=track_data.get("header_size", 12),
        )

    elif track_type == "image":

        image_log = track_data.get("image_log")

        # 🔥 fallback dari session_state
        if image_log is None:
            key = f"image_log_{track_data.get('id', track_data.get('name'))}"
            image_log = st.session_state.get(key)

        if image_log is None:
            print("Image log data missing (matrix format required)")

            return TrackConfig(
                name=track_data.get("name", "Image Track"),
                type="image"
            )

        image_config = ImageLogTrackConfig(
            depth=image_log["depth"],
            matrix=image_log["matrix"],
            channel_names=image_log.get("channels", []),

            left_value=track_data.get("left_value", 2.2),
            right_value=track_data.get("right_value", 2.75),

            orientation=track_data.get("orientation", "normal"),
            shift=track_data.get("shift", 0.0),

            colormap=track_data.get("colormap", "Viridis"),
            show_scale=True
        )

        return TrackConfig(
            name=track_data.get("name", "Image Log Track"),
            type="image",
            image_config=image_config,
            header_color=track_data.get("header_color", "#000000"),
            header_size=track_data.get("header_size", 12),
        )
    
    elif track_type == "nmr":

        nmr_cfg = track_data.get("nmr", {})

        return TrackConfig(
            name=track_data.get("name", "NMR Track"),
            type="nmr",

            nmr_t2_col=nmr_cfg.get("nmr_t2_col"),
            nmr_por_col=nmr_cfg.get("nmr_por_col"),

            nmr_log_scale=nmr_cfg.get("nmr_log_scale", True),
            nmr_t2_cutoff=nmr_cfg.get("nmr_t2_cutoff", 33.0),

            nmr_show_tcmr=nmr_cfg.get("nmr_show_tcmr", True),
            nmr_show_bvi=nmr_cfg.get("nmr_show_bvi", True),
            nmr_show_ffi=nmr_cfg.get("nmr_show_ffi", True),

            nmr_colormap=nmr_cfg.get("nmr_colormap", "viridis"),

            header_color=track_data.get("header_color", "#000000"),
            header_size=track_data.get("header_size", 12),
        )

    else:

        raise ValueError(f"Unknown track type: {track_type}")