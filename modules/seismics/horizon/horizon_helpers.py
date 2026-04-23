def save_manual_pick(inline, xline, t):
    import numpy as np
    import streamlit as st

    key = "manual_horizon"

    if key not in st.session_state:
        st.session_state[key] = {}

    st.session_state[key][(inline, xline)] = t

def auto_pick_horizon(cube, threshold):
    import numpy as np

    horizon = np.zeros((cube.shape[0], cube.shape[1]))

    for i in range(cube.shape[0]):
        for j in range(cube.shape[1]):
            trace = cube[i, j, :]

            idx = np.where(trace > threshold)[0]

            if len(idx) > 0:
                horizon[i, j] = idx[0]
            else:
                horizon[i, j] = np.nan

    return horizon

def propagate_horizon(cube, inline_idx, seed_x, seed_t, window=3):
    import numpy as np

    nx, ny, nz = cube.shape

    horizon = np.full((nx, ny), np.nan)

    for i in range(nx):

        for j in range(ny):

            trace = cube[i, j, :]

            # search local window around seed time
            tmin = max(seed_t - window, 0)
            tmax = min(seed_t + window, nz-1)

            segment = trace[tmin:tmax]

            if len(segment) == 0:
                continue

            # pick max amplitude (Petrel-like simple tracking)
            local_idx = np.argmax(np.abs(segment))

            horizon[i, j] = tmin + local_idx

    return horizon

def auto_track_horizon(cube, inline_idx, seed_x, seed_t, time_window=5, amp_window=0.2):
    import numpy as np

    nx, ny, nz = cube.shape

    horizon = np.full((nx, ny), np.nan)

    seed_amp = cube[inline_idx, seed_x, seed_t]

    for i in range(nx):
        for j in range(ny):

            trace = cube[i, j, :]

            tmin = max(seed_t - time_window, 0)
            tmax = min(seed_t + time_window, nz - 1)

            window = trace[tmin:tmax]

            if len(window) == 0:
                continue

            # amplitude similarity constraint
            amp_diff = np.abs(window - seed_amp)

            best = np.argmin(amp_diff)

            if amp_diff[best] < amp_window * np.std(trace):

                horizon[i, j] = tmin + best

    return horizon

def manual_track_horizon(seeds, cube_shape):
    import numpy as np
    from scipy.interpolate import griddata

    nx, ny, nz = cube_shape

    if len(seeds) < 2:
        return None

    pts = [(s[0], s[1]) for s in seeds]  # inline, xline
    vals = [s[2] for s in seeds]         # time

    grid_x, grid_y = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")

    horizon = griddata(
        pts,
        vals,
        (grid_x, grid_y),
        method="linear"
    )

    return horizon