import numpy as np
import pandas as pd
import streamlit as st
from modules.reservoir.core.fluid import standing_bo

from modules.reservoir.core.scenario_router import route_by_fluid_type

"""
Current qi uses oil radial approximation.
Gas deliverability equation not implemented yet.

Used for:
- oil
- temporary gas approximation

Future improvement:
- implement gas deliverability equation
- route qi by fluid system
"""

def compute_qi_oil(k, h, dp, mu, rw, re, skin):
    """
    Radial flow equation (oil rate approximation)

    q = (0.00708 * k * h * ΔP) /
        (μ * (ln(re/rw) + skin))

    unit:
        STB/day (field unit)
    """

    rw = np.maximum(rw, 1e-6)
    re = np.maximum(re, rw + 1e-6)
    mu = np.maximum(mu, 1e-6)

    denom = np.log(re / rw) + skin
    denom = np.where(np.abs(denom) < 1e-6, 1e-6, denom)

    q = (0.00708 * k * h * dp) / (mu * denom)

    return q

def compute_qi_gas(
    k,
    h,
    p_res,
    pwf,
    mu_g,
    z,
    temp,
    rw,
    re,
    skin
):
    """
    Simplified gas deliverability equation.

    Returns:
        MSCF/day approximation
    """

    rw = max(rw, 1e-6)
    re = max(re, rw + 1e-6)

    mu_g = max(mu_g, 1e-6)
    z = max(z, 1e-6)
    temp = max(temp, 1e-6)

    denom = np.log(re / rw) + skin

    if abs(denom) < 1e-6:
        denom = 1e-6

    qg = (
        k * h * (p_res**2 - pwf**2)
    ) / (
        1422 * temp * mu_g * z * denom
    )

    return max(qg, 0.0)

def safe_range(r):

    if not isinstance(r, (tuple, list)) or len(r) != 2:
        return None

    try:
        a = float(r[0])
        b = float(r[1])

        if not np.isfinite(a) or not np.isfinite(b):
            return None

        if a > b:
            a, b = b, a

        return (a, b)

    except:
        return None

def get_range(ranges, key):
    return safe_range(ranges.get(key))

def require_range(ranges, key):

    rng = get_range(ranges, key)

    if rng is None:
        raise ValueError(
            f"Missing or invalid range for parameter: {key}"
        )

    return rng

def run_monte_carlo(n, scenario_ranges, scenario):
    results = []

    fluid_system = scenario.get("fluid_system", "oil")

    # =========================
    # CORE FLOW (MANDATORY)
    # =========================
    flow_required_core = ["permeability", "viscosity", "rw", "re", "skin"]

    flow_ready = all(
        get_range(scenario_ranges, k) is not None
        for k in flow_required_core
    )

    # =========================
    # PRESSURE OPTIONAL (NEW SAFE HANDLING)
    # =========================
    pressure_available = get_range(scenario_ranges, "pressure") is not None

    for _ in range(n):

        # =========================
        # RESERVOIR (UNCHANGED)
        # =========================
        rng = get_range(scenario_ranges, "area")
        if rng is None:
            continue
        area = np.random.uniform(*rng)

        rng = get_range(scenario_ranges, "thickness")
        if rng is None:
            continue
        h = np.random.uniform(*rng)

        rng = get_range(scenario_ranges, "porosity")
        if rng is None:
            continue
        phi = np.random.uniform(*rng)

        rng = get_range(scenario_ranges, "sw")
        if rng is None:
            continue
        sw = np.random.uniform(*rng)

        rng = get_range(scenario_ranges, "ntg")
        if rng is None:
            continue
        ntg = np.random.uniform(*rng)

        rng = get_range(scenario_ranges, "rf")
        if rng is None:
            continue
        rf = np.random.uniform(*rng)

        # =========================
        # FLUID INIT (UNCHANGED)
        # =========================
        api = rs = gamma_g = temp = None
        bo = bg = z = None

        temp_rng = get_range(scenario_ranges, "temp")
        if temp_rng:
            temp = np.random.uniform(*temp_rng)

        if fluid_system in ["oil", "gas_oil"]:

            api_rng = get_range(scenario_ranges, "api")
            if api_rng:
                api = np.random.uniform(*api_rng)

            rs_rng = get_range(scenario_ranges, "rs")
            if rs_rng:
                rs = np.random.uniform(*rs_rng)

            gas_sg_rng = get_range(scenario_ranges, "gas_sg")
            if gas_sg_rng:
                gamma_g = np.random.uniform(*gas_sg_rng)

            bo_rng = get_range(scenario_ranges, "bo")
            if bo_rng:
                bo = np.random.uniform(*bo_rng)
            elif all(v is not None for v in [rs, gamma_g, api, temp]):
                bo = standing_bo(rs, gamma_g, api, temp)

        if fluid_system in ["gas", "gas_oil"]:

            bg_rng = get_range(scenario_ranges, "bg")
            if bg_rng:
                bg = np.random.uniform(*bg_rng)

            z_rng = get_range(scenario_ranges, "z")
            if z_rng:
                z = np.random.uniform(*z_rng)

        # fallback
        z = 0.9 if z is None else z
        temp = 520 if temp is None else temp

        # =========================
        # INPUT VECTOR (UNCHANGED)
        # =========================
        r = {
            "area": area,
            "thickness": h,
            "porosity": phi,
            "sw": sw,
            "ntg": ntg,
        }

        if temp is not None: r["temp"] = temp
        if api is not None: r["api"] = api
        if rs is not None: r["rs"] = rs
        if gamma_g is not None: r["gas_sg"] = gamma_g
        if bo is not None: r["bo"] = bo
        if bg is not None: r["bg"] = bg
        if z is not None: r["z"] = z

        # =========================
        # ROUTER (UNCHANGED)
        # =========================
        result = route_by_fluid_type(fluid_system, r)

        oiip = result.get("oil", 0.0)
        giip = result.get("gas", 0.0)

        rf = rf if rf is not None else 0.0

        recoverable_oil = oiip * rf if oiip else 0.0
        recoverable_gas = giip * rf if giip else 0.0
        recoverable_total = recoverable_oil + recoverable_gas

        # =========================
        # FLOW (FIXED + SAFE + NO SILENT FAIL)
        # =========================
        qi_oil = qi_gas = None

        if flow_ready:

            flow_params = {}

            # NOTE: pressure OPTIONAL now
            flow_keys = flow_required_core.copy()

            if pressure_available:
                flow_keys.append("pressure")

            for key in flow_keys:
                rng_k = get_range(scenario_ranges, key)

                if rng_k is None:
                    flow_params = None
                    break

                flow_params[key] = np.random.uniform(*rng_k)

            if flow_params is None:
                # still continue MC (NO FULL BREAK)
                continue

            k_val = flow_params["permeability"]
            mu = flow_params["viscosity"]
            rw = flow_params["rw"]
            re = flow_params["re"]
            skin = flow_params["skin"]

            # =========================
            # PRESSURE SAFE HANDLING
            # =========================
            if "pressure" in flow_params:
                p_res = flow_params["pressure"]
            else:
                p_res = 3000  # SAFE DEFAULT (no MC break)

            pwf = 0.7 * p_res

            # =========================
            # OIL FLOW
            # =========================
            if fluid_system in ["oil", "gas_oil"]:
                dp = max(p_res - pwf, 50)

                qi_oil = compute_qi_oil(
                    k_val, h, dp, mu, rw, re, skin
                )

            # =========================
            # GAS FLOW
            # =========================
            if fluid_system in ["gas", "gas_oil"] and z is not None and temp is not None:

                qi_gas = compute_qi_gas(
                    k=k_val,
                    h=h,
                    p_res=p_res,
                    pwf=pwf,
                    mu_g=mu,
                    z=z,
                    temp=temp,
                    rw=rw,
                    re=re,
                    skin=skin
                )

            qi_total = None

            if qi_oil is not None or qi_gas is not None:
                qi_total = 0.0
                if qi_oil is not None:
                    qi_total += qi_oil
                if qi_gas is not None:
                    qi_total += qi_gas

        # =========================
        # STORE (UNCHANGED OUTPUT)
        # =========================
        results.append({
            **r,
            "fluid_system": fluid_system,
            "scenario": scenario["name"],
            "oiip": oiip,
            "giip": giip,
            "total_inplace": result.get("total"),
            "rf": rf,
            "recoverable_oil": recoverable_oil,
            "recoverable_gas": recoverable_gas,
            "recoverable_total": recoverable_total,
            "qi_oil": qi_oil,
            "qi_gas": qi_gas,
            "qi_total": qi_total,
        })

    return pd.DataFrame(results)