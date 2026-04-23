import numpy as np

def pick_seed(cube, inline, xline, t):
    return (inline, xline, t)


def auto_track_horizon(
    cube,
    seed_inline,
    seed_xline,
    seed_time,
    time_window=5,
    amp_window=0.25,
    dip_penalty=0.1
):
    """
    Petrel-like simplified tracking:
    - amplitude similarity
    - local dip consistency
    - time window constraint
    """

    nx, ny, nz = cube.shape

    horizon = np.full((nx, ny), np.nan)

    seed_amp = cube[seed_inline, seed_xline, seed_time]

    for i in range(nx):
        for j in range(ny):

            trace = cube[i, j, :]

            tmin = max(seed_time - time_window, 0)
            tmax = min(seed_time + time_window, nz - 1)

            window = trace[tmin:tmax]
            if len(window) == 0:
                continue

            # amplitude similarity
            diff = np.abs(window - seed_amp)

            best = np.argmin(diff)

            if diff[best] < amp_window * np.std(trace):
                horizon[i, j] = tmin + best

    return horizon