import numpy as np

def normalize_cube(vol):
    """robust normalization 0-1"""
    if vol is None:
        return None

    vmin = np.nanpercentile(vol, 1)
    vmax = np.nanpercentile(vol, 99)

    if vmax - vmin < 1e-8:
        return np.zeros_like(vol)

    vol = (vol - vmin) / (vmax - vmin)

    return np.clip(vol, 0, 1)


def create_rgb_cube(r, g, b):

    if r is None or g is None or b is None:
        return None

    if r.shape != g.shape or r.shape != b.shape:
        raise ValueError("All cubes must have same shape")

    r = normalize_cube(r)
    g = normalize_cube(g)
    b = normalize_cube(b)

    rgb = np.stack([r, g, b], axis=-1)

    return rgb