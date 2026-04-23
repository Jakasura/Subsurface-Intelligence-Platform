from dataclasses import dataclass
from typing import List, Optional


# =========================================================
# DEPTH WINDOW CONFIG
# =========================================================

@dataclass
class DepthWindow:
    enabled: bool
    window_size: Optional[float] = None
    window_top: Optional[float] = None


# =========================================================
# DEPTH MODEL
# =========================================================
@dataclass
class DepthModel:
    full_values: List[float]
    full_min: float
    full_max: float

    view_values: List[float]
    view_min: float
    view_max: float

    is_sorted: bool
    step: Optional[float] = None

    # -----------------------------------------
    # ALIAS FOR UI COMPATIBILITY
    # -----------------------------------------

    @property
    def min_depth(self):
        return self.full_min

    @property
    def max_depth(self):
        return self.full_max

    @property
    def view_top(self):
        return self.view_min

    @property
    def view_bottom(self):
        return self.view_max

    def validate(self):
        if not self.full_values:
            raise ValueError("Depth array is empty")

        if self.full_min >= self.full_max:
            raise ValueError("Invalid full depth range")

        if not self.view_values:
            raise ValueError("View depth is empty")

        if self.view_min >= self.view_max:
            raise ValueError("Invalid view depth range")

        if not self.is_sorted:
            raise ValueError("Depth values must be sorted ascending")


# =========================================================
# MAIN BUILDER
# =========================================================

def build_depth_model(
    depth_values: List[float],
    top: Optional[float] = None,
    bottom: Optional[float] = None,
    window: Optional[DepthWindow] = None,
) -> DepthModel:
    """
    Build and validate depth model.

    - Sort depth
    - Apply global clipping (top/bottom)
    - Apply window slicing (optional)
    - Detect step
    """

    if not depth_values:
        raise ValueError("Depth values cannot be empty")

    # -----------------------------------------------------
    # SORT DEPTH
    # -----------------------------------------------------
    sorted_depth = sorted(depth_values)

    # -----------------------------------------------------
    # GLOBAL CLIPPING
    # -----------------------------------------------------
    if top is not None:
        sorted_depth = [d for d in sorted_depth if d >= top]

    if bottom is not None:
        sorted_depth = [d for d in sorted_depth if d <= bottom]

    if not sorted_depth:
        raise ValueError("Depth range empty after clipping")

    full_min = sorted_depth[0]
    full_max = sorted_depth[-1]

    # -----------------------------------------------------
    # WINDOW SLICING
    # -----------------------------------------------------
    if window and window.enabled and window.window_size:

        window_top = window.window_top if window.window_top is not None else full_min
        window_bottom = window_top + window.window_size

        view_depth = [
            d for d in sorted_depth
            if window_top <= d <= window_bottom
        ]

        if not view_depth:
            raise ValueError("Depth window produced empty range")

        view_min = view_depth[0]
        view_max = view_depth[-1]

    else:
        # No window → full depth view
        view_depth = sorted_depth
        view_min = full_min
        view_max = full_max

    # -----------------------------------------------------
    # STEP DETECTION (based on full depth)
    # -----------------------------------------------------
    step = _detect_step(sorted_depth)

    depth_model = DepthModel(
        full_values=sorted_depth,
        full_min=full_min,
        full_max=full_max,
        view_values=view_depth,
        view_min=view_min,
        view_max=view_max,
        is_sorted=True,
        step=step,
    )

    depth_model.validate()

    return depth_model


# =========================================================
# STEP DETECTION
# =========================================================

def _detect_step(depth: List[float]) -> Optional[float]:
    """
    Detect uniform depth increment.
    Returns average step if consistent, else None.
    """

    if len(depth) < 3:
        return None

    diffs = [depth[i + 1] - depth[i] for i in range(len(depth) - 1)]

    avg_step = sum(diffs) / len(diffs)
    tolerance = abs(avg_step) * 0.01  # 1% tolerance

    for d in diffs:
        if abs(d - avg_step) > tolerance:
            return None

    return round(avg_step, 6)
    

# =========================================================
# SIMPLE DEPTH RANGE HELPER (Backward Compatibility)
# =========================================================

def compute_depth_range(depth_values):
    """
    Backward compatibility helper.
    Returns (min_depth, max_depth)
    Used by shading_ui.py
    """

    if not depth_values:
        raise ValueError("Depth values cannot be empty")

    sorted_depth = sorted(depth_values)

    return float(sorted_depth[0]), float(sorted_depth[-1])