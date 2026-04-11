import numpy as np
from scipy.ndimage import label


def threshold_mask(attr, vmin, vmax):
    return (attr >= vmin) & (attr <= vmax)


def extract_connected(mask, connectivity=1):
    labeled, num = label(mask)
    return labeled, num


def filter_small_bodies(labeled, min_size=1000):
    import numpy as np

    counts = np.bincount(labeled.ravel())

    # skip label 0 (background)
    remove = (counts < min_size)
    remove[0] = False

    remove_idx = np.where(remove)[0]

    mask_remove = np.isin(labeled, remove_idx)
    labeled[mask_remove] = 0

    return labeled


def labeled_to_mask(labeled):
    return labeled > 0