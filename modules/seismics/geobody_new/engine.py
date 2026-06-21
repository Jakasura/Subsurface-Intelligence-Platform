import numpy as np

from .segmentation import (
    threshold_mask,
    extract_connected,
    filter_small_bodies,
    labeled_to_mask
)

from .constraints import (
    time_window_mask,
    horizon_window_mask,
    between_horizons_mask
)

from .stats import compute_stats
from .attributes import preprocess_attribute


def run_geobody_extraction(
    attr,
    times,
    params,
    constraint_params=None
):

    attr_proc = preprocess_attribute(
        attr,
        smooth_sigma=params["smooth_sigma"],
        use_abs=params["use_abs"]
    )

    mask = threshold_mask(
        attr_proc,
        params["tmin"],
        params["tmax"]
    )

    # ======================================
    # CONSTRAINT
    # ======================================
    if constraint_params:

        mode = constraint_params["mode"]

        if mode == "time":
            c_mask = time_window_mask(
                attr.shape,
                times,
                constraint_params["tmin"],
                constraint_params["tmax"]
            )

        elif mode == "horizon":
            c_mask = horizon_window_mask(
                horizon=
                constraint_params["horizon"],
                times=times,
                window_ms=
                constraint_params["window"],
                mode=
                constraint_params["direction"]
            )

        elif mode == "between":
            c_mask = between_horizons_mask(
                top_horizon=
                constraint_params["top"],
                base_horizon=
                constraint_params["base"],
                times=times
            )
        else:
            c_mask = None

        if c_mask is not None:
            mask = mask & c_mask

    # ======================================
    # SEGMENTATION
    # ======================================
    labeled, _ = extract_connected(mask)
    labeled = filter_small_bodies(labeled, params["min_size"])
    final_mask = labeled_to_mask(labeled)
    unique_labels = np.unique(labeled)
    num_final = len(unique_labels[unique_labels > 0])
    stats = compute_stats(final_mask, attr)
    return final_mask, labeled, stats, num_final