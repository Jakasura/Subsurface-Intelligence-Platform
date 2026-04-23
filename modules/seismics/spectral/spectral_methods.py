import inspect
from .methods.cwt import compute_cwt
from .methods.stransform import compute_stransform
from .methods.matching_pursuit import compute_mp
from .methods.omp import compute_omp

METHOD_REGISTRY = {
    "CWT": compute_cwt,
    "S-Transform": compute_stransform,
    "Matching Pursuit": compute_mp,
    "OMP": compute_omp
}


def compute_spectral(volume, dt, config):

    method = config.method

    if method not in METHOD_REGISTRY:
        raise ValueError(f"Unknown method {method}")

    func = METHOD_REGISTRY[method]

    sig = inspect.signature(func)
    params = sig.parameters

    kwargs = {}

    if "volume" in params:
        kwargs["volume"] = volume
    elif "cube" in params:
        kwargs["cube"] = volume
    elif "data" in params:
        kwargs["data"] = volume.data

    if "dt" in params:
        kwargs["dt"] = dt

    if "config" in params:
        kwargs["config"] = config

    return func(**kwargs)