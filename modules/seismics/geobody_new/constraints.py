import numpy as np


def extract_horizon_array(horizon):

    """
    Support:
    - direct np.ndarray horizon
    - horizon registry dict

    Registry:
    {
        inline,
        crossline,
        twt_ms
    }
    """

    if isinstance(horizon, dict):

        hz = horizon.get("twt_ms", None)

        if hz is None:
            raise ValueError(
                "Horizon dictionary missing twt_ms"
            )

        return hz

    return horizon



# =====================================================
# TIME WINDOW
# =====================================================

def time_window_mask(
    shape,
    times,
    t_min,
    t_max
):

    mask = np.zeros(
        shape,
        dtype=bool
    )

    t_idx = np.where(
        (times >= t_min) &
        (times <= t_max)
    )[0]

    mask[:, :, t_idx] = True

    return mask



# =====================================================
# HORIZON + WINDOW
# =====================================================

def horizon_window_mask(
    horizon,
    times,
    window_ms,
    mode="below"
):

    horizon = extract_horizon_array(horizon)

    n_il, n_xl = horizon.shape
    n_t = len(times)

    mask = np.zeros(
        (n_il, n_xl, n_t),
        dtype=bool
    )


    for i in range(n_il):

        for j in range(n_xl):

            h_time = horizon[i, j]

            if np.isnan(h_time):
                continue


            if mode == "below":

                t_min = h_time
                t_max = h_time + window_ms

            else:

                t_min = h_time - window_ms
                t_max = h_time


            idx = np.where(
                (times >= t_min) &
                (times <= t_max)
            )[0]

            mask[i, j, idx] = True


    return mask



# =====================================================
# BETWEEN HORIZONS
# =====================================================

def between_horizons_mask(
    top_horizon,
    base_horizon,
    times
):

    top_horizon = extract_horizon_array(top_horizon)
    base_horizon = extract_horizon_array(base_horizon)

    n_il, n_xl = top_horizon.shape
    n_t = len(times)


    mask = np.zeros(
        (n_il, n_xl, n_t),
        dtype=bool
    )

    for i in range(n_il):
        for j in range(n_xl):
            top = top_horizon[i, j]
            base = base_horizon[i, j]
            if np.isnan(top) or np.isnan(base):
                continue

            t1 = min(top, base)
            t2 = max(top, base)

            idx = np.where(
                (times >= t1) &
                (times <= t2)
            )[0]


            mask[i, j, idx] = True


    return mask