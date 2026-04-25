import numpy as np
import pandas as pd

from modules.reservoir.core.fluid import standing_bo

from modules.reservoir.core.scenario_router import route_by_fluid_type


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


def safe_range(r):
    if not isinstance(r, (tuple, list)) or len(r) != 2:
        return (0.0, 0.0)
    if r[0] is None or r[1] is None:
        return (0.0, 0.0)
    return (float(r[0]), float(r[1]))

def run_monte_carlo(n, ranges, scenario):
    results = []

    fluid_system = scenario["fluid_system"]

    for _ in range(n):

        # =========================
        # RESERVOIR
        # =========================
        area = np.random.uniform(*safe_range(ranges["area"]))
        h = np.random.uniform(*safe_range(ranges["thickness"]))
        phi = np.random.uniform(*safe_range(ranges["porosity"]))
        sw = np.random.uniform(*safe_range(ranges["sw"]))
        ntg = np.random.uniform(*safe_range(ranges["ntg"]))

        # =========================
        # FLUID (OIL / GAS BASE)
        # =========================
        if "api" in ranges:
            api = np.random.uniform(*safe_range(ranges["api"]))
        else:
            api = None
        rs = np.random.uniform(*safe_range(ranges.get("rs", (0, 0))))
        gamma_g = np.random.uniform(*safe_range(ranges.get("gas_sg", (0, 0))))
        temp = np.random.uniform(*safe_range(ranges.get("temp", (0, 0))))

        # =========================
        # BO / BG LOGIC
        # =========================
        bo = None
        bg = None
        z = None

        if api is None:
            bo = 1.2  # fallback safe reservoir default
        else:
            bo = standing_bo(rs, gamma_g, api, temp)

        if fluid_system in ["gas", "gas_oil"]:
            bg = np.random.uniform(*safe_range(ranges["bg"])) if "bg" in ranges else None
            z = np.random.uniform(*safe_range(ranges["z"])) if "z" in ranges else None

        # =========================
        # BUILD R (STANDARDIZED INPUT)
        # =========================
        r = {
            "area": area,
            "thickness": h,
            "porosity": phi,
            "sw": sw,
            "ntg": ntg,

            "api": api,
            "rs": rs,
            "gas_sg": gamma_g,
            "temp": temp,

            "bo": bo,
            "bg": bg,
            "z": z,
        }

        # =========================
        # FLUID MODEL ROUTING
        # =========================
        result = route_by_fluid_type(fluid_system, r)

        # =========================
        # FLOW (optional)
        # =========================
        qi = None

        required_flow = ["permeability", "viscosity", "rw", "re", "skin"]

        if all(
            k in ranges and isinstance(ranges[k], (tuple, list)) and len(ranges[k]) == 2
            for k in required_flow
        ):

            k_val = np.random.uniform(*ranges["permeability"])
            mu = np.random.uniform(*ranges["viscosity"])
            rw = np.random.uniform(*ranges["rw"])
            re = np.random.uniform(*ranges["re"])
            skin = np.random.uniform(*ranges["skin"])

            dp = 1000  # default

            if "pressure" in ranges:
                p_res = np.random.uniform(*ranges["pressure"])
                dp = max(p_res - (0.7 * p_res), 50)

            qi = compute_qi_radial(k_val, h, dp, mu, rw, re, skin)

        # =========================
        # STORE
        # =========================
        results.append({
            **r,
            "oil": result.get("oil"),
            "gas": result.get("gas"),
            "total": result.get("total"),
            "qi": qi
        })

    return pd.DataFrame(results)