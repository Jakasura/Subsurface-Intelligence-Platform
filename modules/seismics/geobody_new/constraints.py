import numpy as np


def time_window_mask(shape, times, t_min, t_max):
    n_il, n_xl, n_t = shape

    mask = np.zeros(shape, dtype=bool)

    t_idx = np.where((times >= t_min) & (times <= t_max))[0]

    mask[:, :, t_idx] = True

    return mask


def horizon_window_mask(horizon, times, window_ms, mode="below"):
    """
    mode:
        below → horizon + window
        above → horizon - window
    """

    n_il, n_xl = horizon.shape
    n_t = len(times)

    mask = np.zeros((n_il, n_xl, n_t), dtype=bool)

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

            t_idx = np.where((times >= t_min) & (times <= t_max))[0]

            mask[i, j, t_idx] = True

    return mask


def between_horizons_mask(top_horizon, base_horizon, times):

    n_il, n_xl = top_horizon.shape
    n_t = len(times)

    mask = np.zeros((n_il, n_xl, n_t), dtype=bool)

    for i in range(n_il):
        for j in range(n_xl):

            t_top = top_horizon[i, j]
            t_base = base_horizon[i, j]

            if np.isnan(t_top) or np.isnan(t_base):
                continue

            t_idx = np.where((times >= t_top) & (times <= t_base))[0]

            mask[i, j, t_idx] = True

    return mask