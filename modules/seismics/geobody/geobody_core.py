import numpy as np
from scipy import ndimage

def extract_geobody(
    cube,
    mode="above",
    threshold=None,
    threshold_low=None,
    threshold_high=None,
    min_size=50,
    connectivity=1,
    apply_morphology=False
):
    """
    Enhanced Geobody Extraction

    connectivity:
        1 = 6-connectivity
        2 = 18-connectivity
        3 = 26-connectivity
    """

    # ---------------------------
    # THRESHOLDING
    # ---------------------------
    if mode == "above":
        mask = cube > threshold

    elif mode == "below":
        mask = cube < threshold

    elif mode == "range":
        mask = (cube > threshold_low) & (cube < threshold_high)

    else:
        raise ValueError("Invalid mode")

    # ---------------------------
    # MORPHOLOGY (optional)
    # ---------------------------
    if apply_morphology:
        mask = ndimage.binary_opening(mask)
        mask = ndimage.binary_closing(mask)

    # ---------------------------
    # CONNECTED COMPONENT
    # ---------------------------
    structure = ndimage.generate_binary_structure(3, connectivity)
    labeled, num = ndimage.label(mask, structure=structure)

    sizes = ndimage.sum(mask, labeled, range(1, num + 1))

    clean_mask = np.zeros_like(mask)

    for i, size in enumerate(sizes):
        if size >= min_size:
            clean_mask[labeled == (i + 1)] = 1

    return clean_mask, labeled, sizes