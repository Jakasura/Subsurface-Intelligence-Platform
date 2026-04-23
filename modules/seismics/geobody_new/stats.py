import numpy as np


def compute_stats(mask, cube=None):
    volume = int(np.sum(mask))

    stats = {
        "volume_voxels": volume
    }

    if cube is not None and volume > 0:
        stats["mean_value"] = float(cube[mask].mean())
        stats["min_value"] = float(cube[mask].min())
        stats["max_value"] = float(cube[mask].max())

    return stats