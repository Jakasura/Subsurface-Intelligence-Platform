import numpy as np


def compute_percentiles(data):
    return {
        "P10": np.percentile(data, 90),
        "P50": np.percentile(data, 50),
        "P90": np.percentile(data, 10),
    }