import inspect

from .methods.stft import compute_stft
from .methods.cwt import compute_cwt
from .methods.stransform import compute_stransform
from .methods.matching_pursuit import compute_mp


METHOD_REGISTRY = {
    "STFT": compute_stft,
    "CWT": compute_cwt,
    "S-Transform": compute_stransform,
    "Matching Pursuit": compute_mp
}


def compute_spectral(volume, dt, config):

    method = config.method

    if method not in METHOD_REGISTRY:
        raise ValueError(f"Unknown method {method}")

    func = METHOD_REGISTRY[method]

    # =========================
    # SMART ARG DISPATCHER
    # =========================
    sig = inspect.signature(func)
    params = sig.parameters

    kwargs = {}

    # volume / cube compatibility layer
    if "volume" in params:
        kwargs["volume"] = volume
    elif "cube" in params:
        kwargs["cube"] = volume
    elif "data" in params:
        kwargs["data"] = volume.data

    # dt
    if "dt" in params:
        kwargs["dt"] = dt

    # config
    if "config" in params:
        kwargs["config"] = config

    return func(**kwargs)