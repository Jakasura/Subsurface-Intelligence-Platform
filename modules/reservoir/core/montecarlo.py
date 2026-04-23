import numpy as np
import pandas as pd

from modules.reservoir.core.volumetrics import calculate_oiip
from modules.reservoir.core.fluid import standing_bo


def compute_qi_radial(k, h, dp, mu, rw, re, skin):
    """
    Radial flow equation (oil rate approximation)
    q = (0.00708 * k * h * ΔP) / (μ * (ln(re/rw) + skin))
    unit: STB/day (field unit)
    """

    # safety guards
    rw = np.maximum(rw, 1e-6)
    re = np.maximum(re, rw + 1e-6)
    mu = np.maximum(mu, 1e-6)

    denom = np.log(re / rw) + skin
    denom = np.where(np.abs(denom) < 1e-6, 1e-6, denom)

    q = (0.00708 * k * h * dp) / (mu * denom)

    return q


def run_monte_carlo(n, ranges, fluid):

    results = []

    for _ in range(n):

        # =========================
        # RESERVOIR
        # =========================
        area = np.random.uniform(*ranges["area"])
        h = np.random.uniform(*ranges["thickness"])
        phi = np.random.uniform(*ranges["porosity"])
        sw = np.random.uniform(*ranges["sw"])
        ntg = np.random.uniform(*ranges["ntg"])
        rf = np.random.uniform(*ranges["rf"]) if "rf" in ranges else None

        # =========================
        # FLUID
        # =========================
        api = np.random.uniform(*ranges["api"])
        rs = np.random.uniform(*ranges["rs"])
        gamma_g = np.random.uniform(*ranges["gas_sg"])
        temp = np.random.uniform(*ranges["temp"])

        # =========================
        # BO
        # =========================
        if "bo" in ranges:
            bo = np.random.uniform(*ranges["bo"])
        else:
            bo = standing_bo(rs, gamma_g, api, temp)

        # =========================
        # OIIP
        # =========================
        oiip = calculate_oiip(area, h, phi, sw, ntg, bo)

        # =========================
        # FLOW (OPTIONAL)
        # =========================
        qi = None

        if all(k in ranges for k in ["permeability", "viscosity", "rw", "re", "skin"]):

            k_val = np.random.uniform(*ranges["permeability"])
            mu = np.random.uniform(*ranges["viscosity"])
            rw = np.random.uniform(*ranges["rw"])
            re = np.random.uniform(*ranges["re"])
            skin = np.random.uniform(*ranges["skin"])

            # pressure handling
            if "pressure" in ranges:
                p_res = np.random.uniform(*ranges["pressure"])
                p_wf = fluid.get("pwf", 1000) if fluid else 1000
                dp = max(p_res - p_wf, 50)  # minimal drawdown
            else:
                dp = 1000  # fallback default

            qi = compute_qi_radial(k_val, h, dp, mu, rw, re, skin)

        # =========================
        # STORE RESULT
        # =========================
        results.append({
            "area": area,
            "thickness": h,
            "porosity": phi,
            "sw": sw,
            "ntg": ntg,
            "rf": rf,
            "bo": bo,
            "oiip": oiip,
            "qi": qi
        })

    return pd.DataFrame(results)