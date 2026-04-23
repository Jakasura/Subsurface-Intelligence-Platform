import numpy as np


# =========================================================
# EXPONENTIAL DECLINE
# =========================================================
def exponential_decline(qi, di, t):
    """
    Exponential decline

    q(t) = qi * exp(-di * t)

    Parameters:
    - qi : initial rate
    - di : decline rate (per year)
    - t  : time array

    Returns:
    - rate array
    """
    return qi * np.exp(-di * t)


# =========================================================
# HYPERBOLIC DECLINE
# =========================================================
def hyperbolic_decline(qi, di, b, t):
    """
    Hyperbolic decline

    q(t) = qi / (1 + b*di*t)^(1/b)
    """
    return qi / np.power((1 + b * di * t), (1 / b))


# =========================================================
# HARMONIC DECLINE (b = 1)
# =========================================================
def harmonic_decline(qi, di, t):
    """
    Harmonic decline

    q(t) = qi / (1 + di*t)
    """
    return qi / (1 + di * t)


# =========================================================
# GENERIC DECLINE WRAPPER
# =========================================================
def compute_decline(qi, di, t, model="exponential", b=None):
    """
    Wrapper to select decline model
    """
    model = model.lower()

    if model == "exponential":
        return exponential_decline(qi, di, t)

    elif model == "hyperbolic":
        if b is None:
            raise ValueError("Hyperbolic model requires b-factor")
        return hyperbolic_decline(qi, di, b, t)

    elif model == "harmonic":
        return harmonic_decline(qi, di, t)

    else:
        raise ValueError(f"Unknown model: {model}")


# =========================================================
# CUMULATIVE PRODUCTION
# =========================================================
def cumulative_production(rate, t):
    """
    Numerical integration (trapezoidal)

    Returns cumulative production over time
    """
    return np.cumsum(np.diff(t, prepend=0) * rate)


# =========================================================
# EUR ESTIMATION
# =========================================================
def estimate_eur(rate, t):
    """
    Estimate ultimate recovery
    """
    cum = cumulative_production(rate, t)
    return cum[-1]