from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Optional
from typing_extensions import Literal
from pydantic import BaseModel

# =========================================================
# CURVE CONFIG
# =========================================================
@dataclass
class CurveConfig:
    name: str
    unit: str = ""
    xmin: Optional[float] = None
    xmax: Optional[float] = None

    scale_type: Literal["linear", "log"] = "linear"
    reverse: bool = False

    # Line
    line_enabled: bool = True
    color: Optional[str] = None
    style: str = "solid"
    width: float = 1.5

    # Marker
    marker_enabled: bool = False
    marker_symbol: str = "circle"
    marker_color: str = "#22d3ee"
    marker_size: int = 6

    # Label
    label_enabled: bool = False
    label_size: int = 12
    label_precision: int = 2
    label_color: Optional[str] = None
    label_position: str = "top"       # top, bottom, left, right, center
    label_step: float = 50.0          # step tiap label

    # Shading
    shading: Optional["ShadingConfig"] = None

    # 🔹 Hover customization per curve
    hover_enabled: bool = True
    hover_precision: Optional[int] = None

    def validate(self):
        if self.xmin is not None and self.xmax is not None:
            if self.xmin >= self.xmax:
                raise ValueError(
                    f"Invalid range for curve '{self.name}': xmin must be < xmax"
                )
        if self.scale_type not in ["linear", "log"]:
            raise ValueError(f"Invalid scale_type for curve '{self.name}'")


# =========================================================
# SHADING CONFIG
# =========================================================
@dataclass
class ShadingConfig:
    enabled: bool = False
    type: str = "baseline"
    curves: List[str] = field(default_factory=list)

    baseline: Optional[float] = None
    xmin: Optional[float] = None
    xmax: Optional[float] = None

    color: str = "#888888"
    opacity: float = 0.3

    pattern: str = "Solid"
    pattern_size: int = 6
    pattern_density: float = 0.4

    enable_colorscale: bool = False
    colorscale: Optional[str] = None

    fill_mode: str = "full"
    direction: str = "left"

    # baseline multi
    baseline_mode: str = "Left"

    color_single: str = "#888888"
    color_left: Optional[str] = "#ff0000"
    color_right: Optional[str] = "#00ff00"

    pattern_left: Optional[str] = None
    pattern_size_left: Optional[int] = None
    pattern_density_left: Optional[float] = None
    opacity_left: Optional[float] = None

    pattern_right: Optional[str] = None
    pattern_size_right: Optional[int] = None
    pattern_density_right: Optional[float] = None
    opacity_right: Optional[float] = None

# =========================================================
# ZONE CONFIG
# =========================================================
@dataclass
class ZoneConfig:
    name: str
    top: float
    bottom: float
    color: str = "#dddddd"


# =========================================================
# LITHOLOGY ENTRY
# =========================================================
@dataclass
class LithologyEntry:
    name: str
    color: str = "#cccccc"
    lithology_mode: str = "calculated"

# =========================================================
# IMAGE TRACK CONFIG (FIXED)
# =========================================================
@dataclass
class ImageLogTrackConfig:
    depth: List[float]
    matrix: List[List[float]]   # [depth_index][channel_values]
    channel_names: List[str]

    # UI config
    left_value: float = 2.2
    right_value: float = 2.75

    orientation: str = "normal"   # normal / reverse / shift
    shift: float = 0.0

    colormap: str = "Viridis"
    show_scale: bool = True

# =========================================================
# TRACK CONFIG
# =========================================================
@dataclass
class TrackConfig:
    name: str
    type: str = "curve"   # curve / lithology / triple_combo
    scale_type: str = "linear"

    curves: List[CurveConfig] = field(default_factory=list)
    lithologies: List[LithologyEntry] = field(default_factory=list)
    zones: List[ZoneConfig] = field(default_factory=list)
    shading: Optional[ShadingConfig] = None

    header_color: str = "#000000"
    header_size: int = 12

    legend_title: str = "Lithology"
    legend_title_size: int = 12

    # 🔹 Triple combo support
    track1_curves: List[CurveConfig] = field(default_factory=list)
    track2_curves: List[CurveConfig] = field(default_factory=list)
    track3_curves: List[CurveConfig] = field(default_factory=list)

    # lithology input config
    depth_col: Optional[str] = None
    rhob_col: Optional[str] = None
    nphi_col: Optional[str] = None
    gr_col: Optional[str] = None
    dt_col: Optional[str] = None
    rt_col: Optional[str] = None

    fluid_density: float = 1.0
    gr_clean: float = 30.0
    gr_shale: float = 120.0
    smoothing_window: int = 5
    classification_mode: str = "enhanced"

    # optional lithology header/render options
    header_mode: str = "pattern"
    pattern_images: Optional[Any] = None

    # 🔹 Depth Window support per track
    window_enabled: bool = False
    window_size: Optional[float] = None
    window_top: Optional[float] = None

    # 🔹 NEW: lithology mode
    lithology_mode: str = "calculated"   # "calculated" atau "manual"

    # 🔹 Hover behavior per track
    sync_hover: Optional[bool] = None     # override global
    show_units: Optional[bool] = None
    hover_precision: Optional[int] = None

    # =========================================================
    # NMR CONFIG
    # =========================================================
    nmr_t2_col: Optional[str] = None
    nmr_por_col: Optional[str] = None

    nmr_log_scale: bool = True

    nmr_t2_cutoff: float = 33.0   # ms default cutoff

    nmr_show_tcmr: bool = True
    nmr_show_bvi: bool = True
    nmr_show_ffi: bool = True

    nmr_colormap: str = "viridis"
    nmr_normalization: str = "percentile"  # auto / percentile / minmax

    nmr_vmin: Optional[float] = None
    nmr_vmax: Optional[float] = None


    # =========================================================
    # IMAGE CONFIG (FIXED)
    # =========================================================
    image_config: Optional[ImageLogTrackConfig] = None

    def validate(self):
        if self.type == "curve" and not self.curves:
            raise ValueError(
                f"Track '{self.name}' is type 'curve' but has no curves defined."
            )

        if self.type == "lithology":
            has_old_lith = bool(self.lithologies)
            has_new_lith_inputs = any([self.rhob_col, self.nphi_col, self.gr_col, self.dt_col, self.rt_col])
            if not has_old_lith and not has_new_lith_inputs:
                raise ValueError(f"Track '{self.name}' is type 'lithology' but has no lithology inputs.")

        if self.type == "triple_combo":
            if not (self.track1_curves or self.track2_curves or self.track3_curves):
                raise ValueError(f"Track '{self.name}' is type 'triple_combo' but has no curves defined.")

        all_curves = self.curves + self.track1_curves + self.track2_curves + self.track3_curves
        for curve in all_curves:
            curve.validate()

# =========================================================
# GLOBAL CONFIG
# =========================================================
class LogDisplayConfig(BaseModel):
    depth: List[float]
    tracks: List[TrackConfig]
    las: Optional[Any] = None
    depth_unit: str = ""
    track_width_mode: Literal["auto", "manual"] = "auto"

    single_pdf_scale: float = 2.0
    single_pdf_pixel_density: float = 3.5    
    theme: str = "light"
    depth_label: str = "Depth"
    reverse_depth: bool = True

    company: str = ""
    field: str = ""
    well: str = ""
    date: str = ""

    row_heights: List[float] = [0.06, 0.12, 0.82]
    horizontal_spacing: float = 0.02
    vertical_spacing: float = 0.02

    full_depth_min: Optional[float] = None
    full_depth_max: Optional[float] = None
    view_depth_min: Optional[float] = None
    view_depth_max: Optional[float] = None

    # 🔥 depth window info
    window_enabled: bool = False
    window_size: Optional[float] = None
    window_top: Optional[float] = None

    # =========================================================
    # HOVER CONFIG (NEW)
    # =========================================================
    hover_mode: Literal["closest", "y_unified"] = "closest"
    hover_sync: bool = False              # 🔥 sync antar track
    hover_show_units: bool = True         # tampilkan unit di tooltip
    hover_precision: int = 3              # decimal precision
    hover_depth_precision: int = 2        # depth precision
    hover_crosshair: bool = True          # garis bantu (spike)

    class Config:
        arbitrary_types_allowed = True

# =========================================
# 🔥 Pydantic Forward Ref Fix (WAJIB)
# =========================================
LogDisplayConfig.model_rebuild()