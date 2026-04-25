import numpy as np
import pandas as pd


def compute_percentiles(data):

    empty_result = {
        "P10": np.nan,
        "P50": np.nan,
        "P90": np.nan,
    }

    # =========================
    # NONE GUARD
    # =========================
    if data is None:
        return empty_result

    try:

        # =========================
        # CONVERT TO NUMERIC ARRAY
        # =========================
        data = pd.to_numeric(data, errors="coerce")

        # pandas Series/DataFrame
        if hasattr(data, "dropna"):
            data = data.dropna().values

        # numpy/list/scalar
        else:
            data = np.asarray(data).ravel()
            data = data[np.isfinite(data)]

        # =========================
        # EMPTY GUARD
        # =========================
        if len(data) == 0:
            return empty_result

        # =========================
        # PERCENTILES
        # =========================
        return {
            "P10": np.percentile(data, 90),
            "P50": np.percentile(data, 50),
            "P90": np.percentile(data, 10),
        }

    except Exception:
        return empty_result