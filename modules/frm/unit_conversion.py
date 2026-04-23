import numpy as np
import pandas as pd


def convert_velocity(series, input_type, unit):

    x = pd.to_numeric(series, errors="coerce")

    if input_type == "Velocity":

        if unit == "m/s":
            return x

        if unit == "ft/s":
            return x * 0.3048

    if input_type == "Slowness":

        if unit == "us/ft":
            return 304800 / x

        if unit == "us/m":
            return 1e6 / x

    return x



def convert_density(series, unit):

    x = pd.to_numeric(series, errors="coerce")

    if unit == "g/cc":
        return x

    if unit == "kg/m3":
        return x / 1000

    return x

# ======================
# NEW
# ======================
def convert_porosity(series, unit):

    x = pd.to_numeric(series, errors="coerce")

    if unit in ["fraction", "v/v", "frac"]:
        return x

    if unit in ["pu", "%", "pct"]:
        return x / 100

    return x