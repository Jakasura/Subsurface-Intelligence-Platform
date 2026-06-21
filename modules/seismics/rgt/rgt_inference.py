from pathlib import Path
import gdown

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

# =====================================================
# CONFIG
# =====================================================
MODEL_NAME = "RGT-Est_CIG-Benchmark.pt"
ULTRA_INFER_SHAPE   = (400,512,512)
HIGH_INFER_SHAPE    = (320,384,384)
MEDIUM_INFER_SHAPE  = (192,256,256)
LOW_INFER_SHAPE     = (128,128,128)
PREVIEW_INFER_SHAPE = (96,96,96)

_MODEL_CACHE = None
_DEVICE_CACHE = None


# =====================================================
# NORMALIZATION
# =====================================================

def normalization(data):

    data = np.asarray(data, dtype=np.float32)

    dmin = np.min(data)
    dmax = np.max(data)

    return (data - dmin) / (dmax - dmin + 1e-6)


def z_score_clip(
    data,
    clp_s=2.0
):

    data = np.asarray(data, dtype=np.float32)

    z = (
        data - np.mean(data)
    ) / (
        np.std(data) + 1e-8
    )

    z = np.clip(
        z,
        -clp_s,
        clp_s
    )

    return normalization(z)


# =====================================================
# DEVICE
# =====================================================

def get_device():

    return (
        "cuda"
        if torch.cuda.is_available()
        else "cpu"
    )


# =====================================================
# MODEL
# =====================================================

MODEL_FILE_ID = (
    "16Z79CgArTb7VR1Uz6G3V0Serav9SdOvK"
)


def get_model_path():

    return (
        Path(__file__).parent /
        MODEL_NAME
    )


def download_model_if_needed():

    model_path = get_model_path()

    if model_path.exists():

        return model_path

    url = (
        f"https://drive.google.com/uc?id="
        f"{MODEL_FILE_ID}"
    )

    print(
        "\nDownloading RGT model "
        "(first run only)...\n"
    )

    try:

        gdown.download(
            url,
            str(model_path),
            quiet=False,
            fuzzy=True
        )

    except Exception as e:

        raise RuntimeError(
            f"Failed downloading model:\n{e}"
        )

    if not model_path.exists():

        raise FileNotFoundError(
            f"Model download failed:\n{model_path}"
        )

    return model_path


def load_rgt_model():

    global _MODEL_CACHE
    global _DEVICE_CACHE

    if _MODEL_CACHE is not None:

        return (
            _MODEL_CACHE,
            _DEVICE_CACHE
        )

    model_path = download_model_if_needed()

    device = get_device()

    model = torch.jit.load(
        str(model_path),
        map_location=device
    )

    model.eval()

    if device == "cuda":

        model = model.half()

    _MODEL_CACHE = model
    _DEVICE_CACHE = device

    return (
        _MODEL_CACHE,
        _DEVICE_CACHE
    )

# =====================================================
# REQUIREMENTS
# =====================================================

def check_rgt_requirements():

    if torch.cuda.is_available():

        return (
            True,
            "CUDA GPU detected. Full RGT available."
        )

    return (
        True,
        "CUDA not available. Preview/Balanced recommended."
    )


# =====================================================
# SHAPE
# =====================================================
def get_infer_shape(mode):

    mode = str(mode).lower()

    mapping = {
        "preview": PREVIEW_INFER_SHAPE,
        "low": LOW_INFER_SHAPE,
        "medium": MEDIUM_INFER_SHAPE,
        "high": HIGH_INFER_SHAPE,
        "ultra": ULTRA_INFER_SHAPE,
    }

    return mapping.get(
        mode,
        MEDIUM_INFER_SHAPE
    )

def estimate_memory_gb(shape):

    voxels = np.prod(shape)

    estimated = (
        voxels *
        3 *
        4 *
        8
    ) / (1024 ** 3)

    return round(
        estimated,
        2
    )


# =====================================================
# MAIN INFERENCE
# =====================================================

def run_rgt_estimation(
    seismic_cube,
    mode="auto"
):

    model, device = load_rgt_model()

    mode = str(mode).lower()

    # -----------------------------------------
    # Select inference shape
    # -----------------------------------------
    if mode == "auto":

        infer_shape = (
            HIGH_INFER_SHAPE
            if device == "cuda"
            else MEDIUM_INFER_SHAPE
        )

    else:

        infer_shape = get_infer_shape(mode)

    # -----------------------------------------
    # CPU safety
    # -----------------------------------------
    if (
        device == "cpu"
        and infer_shape in [
            HIGH_INFER_SHAPE,
            ULTRA_INFER_SHAPE
        ]
    ):
        raise RuntimeError(
            "High/Ultra RGT mode requires CUDA GPU.\n"
            "Use Preview, Low, or Medium."
        )

    # -----------------------------------------
    # Validate input
    # -----------------------------------------

    if seismic_cube is None:

        raise ValueError(
            "Input seismic cube is None."
        )

    if seismic_cube.ndim != 3:

        raise ValueError(
            f"Expected 3D cube, got shape {seismic_cube.shape}"
        )

    seismic_cube = seismic_cube.astype(
        np.float32
    )

    # -----------------------------------------
    # Expected dashboard format:
    #
    # (Inline, Crossline, Time)
    # -----------------------------------------

    n_il, n_xl, n_t = seismic_cube.shape

    # -----------------------------------------
    # Normalize
    # -----------------------------------------

    seismic_cube = (
        z_score_clip(seismic_cube)
        * 2.0
        - 1.0
    )

    # -----------------------------------------
    # Convert to model format
    #
    # (T, IL, XL)
    # -----------------------------------------

    seismic_tensor = torch.from_numpy(
        seismic_cube.transpose(
            2,
            0,
            1
        )
    )[None, None]

    seismic_tensor = F.interpolate(
        seismic_tensor,
        infer_shape,
        mode="trilinear",
        align_corners=False
    )

    if device == "cuda":

        seismic_tensor = seismic_tensor.half()

    input_tensor = torch.cat(
        [
            seismic_tensor,
            torch.zeros_like(seismic_tensor),
            torch.zeros_like(seismic_tensor)
        ],
        dim=1
    ).to(device)

    # -----------------------------------------
    # Inference
    # -----------------------------------------

    try:

        with torch.no_grad():

            padded = nn.ReplicationPad3d(
                8
            )(input_tensor)

            if device == "cuda":

                with torch.autocast(
                    device_type="cuda"
                ):

                    rgt = model(
                        padded
                    )

            else:

                rgt = model(
                    padded
                )

            rgt = rgt[
                :,
                :,
                8:-8,
                8:-8,
                8:-8
            ]

    except RuntimeError as e:

        raise RuntimeError(
            f"RGT inference failed:\n{str(e)}"
        )

    # -----------------------------------------
    # Back to original size
    # -----------------------------------------

    rgt_volume = F.interpolate(
        rgt.float(),
        (
            n_t,
            n_il,
            n_xl
        ),
        mode="trilinear",
        align_corners=False
    )

    rgt_volume = (
        rgt_volume
        .cpu()
        .numpy()[0, 0]
    )

    # -----------------------------------------
    # Normalize output
    # -----------------------------------------

    rgt_volume = z_score_clip(
        rgt_volume
    )

    return rgt_volume