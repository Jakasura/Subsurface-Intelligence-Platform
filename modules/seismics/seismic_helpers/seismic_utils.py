def slice_cube(cube, inline_idx, crossline_idx):
    """
    Ambil slice 2D dari cube 3D
    """
    return cube[inline_idx, :, :]  # contoh ambil inline slice

def slice_viewer(cube, axis="inline"):
    """
    Placeholder untuk slice viewer
    """
    return cube

def frequency_spectrum(slice_data):
    """
    Placeholder untuk frequency spectrum
    """
    import numpy as np
    spectrum = np.abs(np.fft.fft(slice_data, axis=-1))
    return spectrum

