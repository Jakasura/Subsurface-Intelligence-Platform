import numpy as np
import streamlit as st
import tempfile
import os
import logging
import segyio

# Optional: segyio is required for real SEG-Y reading
try:
    import segyio
    SEGYO_AVAILABLE = True
except ImportError:
    SEGYO_AVAILABLE = False

# --------------------------------------------------
# LOGGER SETUP
# --------------------------------------------------
logger = logging.getLogger("seismic_io")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(levelname)s] %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)


# --------------------------------------------------
# MAIN IO FUNCTION
# --------------------------------------------------
logger = logging.getLogger(__name__)

def load_seismic_file(file_input, inline_field=None, crossline_field=None):
    """
    Load SEG-Y file from:
    - Streamlit UploadedFile
    - file path string
    """

    if file_input is None:
        raise ValueError("No file provided")

    tmp_path = None
    created_temp = False

    try:
        # ==================================================
        # CASE 1 — If input is already a file path (string)
        # ==================================================
        if isinstance(file_input, str):
            file_path = file_input

        # ==================================================
        # CASE 2 — If input is UploadedFile object
        # ==================================================
        else:
            file_input.seek(0)

            with tempfile.NamedTemporaryFile(delete=False, suffix=".sgy") as tmp:
                tmp.write(file_input.read())
                tmp_path = tmp.name
                file_path = tmp_path
                created_temp = True

        # ==================================================
        # LOAD SEGY
        # ==================================================
        cube, header = _load_segy(
            file_path,
            inline_field=inline_field,
            crossline_field=crossline_field
        )

        return cube, header

    except Exception as e:
        logger.error(f"SEG-Y load failed: {e}")
        raise RuntimeError(f"Seismic loading failed: {e}")

    finally:
        # Only delete if we created temp file
        if created_temp and tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

# --------------------------------------------------
# SEG-Y LOADER
# --------------------------------------------------
def _load_segy(filepath, inline_field=None, crossline_field=None):

    try:
        open_kwargs = dict(strict=False)

        # Optional geometry override
        if inline_field is not None and crossline_field is not None:
            open_kwargs["iline"] = inline_field
            open_kwargs["xline"] = crossline_field

        with segyio.open(filepath, "r", **open_kwargs) as f:

            f.mmap()

            # If geometry not built automatically
            if len(f.ilines) == 0 or len(f.xlines) == 0:
                segyio.tools.wrap(f)

            inlines = np.array(f.ilines)
            crosslines = np.array(f.xlines)
            samples = np.array(f.samples)

            n_il = len(inlines)
            n_xl = len(crosslines)
            n_t = len(samples)

            cube = segyio.tools.cube(f)

            # Ensure cube shape = (IL, XL, T)
            if cube.shape[0] == n_t:
                cube = np.transpose(cube, (1, 2, 0))

            cube = cube.astype(np.float32)

            header = {
                "n_inline": n_il,
                "n_crossline": n_xl,
                "n_samples": n_t,
                "inlines": inlines.tolist(),
                "crosslines": crosslines.tolist(),
                "inline_range": (int(inlines.min()), int(inlines.max())),
                "crossline_range": (int(crosslines.min()), int(crosslines.max())),
                "sample_interval_ms": segyio.tools.dt(f) / 1000.0,
            }

        return cube, header

    except Exception as e:
        raise RuntimeError(f"SEG-Y parsing error: {e}")


def detect_segy_dimension(file_path):
    with segyio.open(file_path, "r", ignore_geometry=True) as f:

        header0 = f.header[0]

        has_inline = segyio.TraceField.INLINE_3D in header0
        has_crossline = segyio.TraceField.CROSSLINE_3D in header0

        if has_inline and has_crossline:
            return "3D"
        else:
            return "2D"
