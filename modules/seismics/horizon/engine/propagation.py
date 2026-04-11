import numpy as np

def propagate_with_dip(cube, seed_i, seed_j, seed_t, dip_weight=0.3):
    nx, ny, nz = cube.shape
    horizon = np.full((nx, ny), np.nan)

    horizon[seed_i, seed_j] = seed_t

    for i in range(nx):
        for j in range(ny):

            trace = cube[i, j, :]

            search_window = trace[max(seed_t-5,0):seed_t+5]
            if len(search_window) == 0:
                continue

            local_t = np.argmax(np.abs(search_window)) + max(seed_t-5,0)

            # dip smoothing constraint (Petrel-like behavior)
            neighbors = []

            if i > 0:
                neighbors.append(horizon[i-1, j])
            if j > 0:
                neighbors.append(horizon[i, j-1])

            neighbors = [n for n in neighbors if not np.isnan(n)]

            if neighbors:
                avg = np.mean(neighbors)
                local_t = (1-dip_weight)*local_t + dip_weight*avg

            horizon[i, j] = local_t

    return horizon