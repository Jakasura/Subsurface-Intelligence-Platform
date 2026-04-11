def apply_processing(cube):
    """
    Placeholder: filtering, deconvolution, gain correction, normalisasi
    """
    # Contoh: normalisasi sederhana
    cube = (cube - cube.min()) / (cube.max() - cube.min())
    return cube
