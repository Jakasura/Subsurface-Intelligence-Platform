import numpy as np
import pandas as pd


DEFAULT_FLUIDS = {
    "WATER": {"k": 2.8, "rho": 1.05},
    "OIL": {"k": 1.2, "rho": 0.85},
    "GAS": {"k": 0.02, "rho": 0.2},
}


def run_fluid_substitution(
    df,
    vp,
    vs,
    rho,
    phi,
    fluids=DEFAULT_FLUIDS,
    k_matrix=36,
    k_initial=2.8,
):

    vp = pd.to_numeric(vp, errors="coerce")
    vs = pd.to_numeric(vs, errors="coerce")
    rho = pd.to_numeric(rho, errors="coerce")
    phi = pd.to_numeric(phi, errors="coerce")

    out = df.copy()

    # =====================================
    # ELASTIC MODULI FROM INPUT
    # =====================================
    MOD_SCALE = 1e-6

    mu = rho * vs**2 * MOD_SCALE

    k_sat = (
        rho * vp**2 * MOD_SCALE
        - 4/3 * mu
    )

    # dry rock modulus
    k_dry = (
        k_sat * (phi * (k_matrix / k_initial - 1) + 1)
        - k_matrix
    ) / (
        phi * (k_matrix / k_initial - 1)
        + k_sat / k_matrix
    )

    # =====================================
    # FLUID LOOP
    # =====================================

    for fluid, props in fluids.items():

        k_fl = props["k"]
        rho_fl = props["rho"]

        den = (
            phi / k_fl
            + (1 - phi) / k_matrix
            - k_dry / (k_matrix**2)
        )

        k_new = k_dry + (
            (1 - k_dry / k_matrix) ** 2
        ) / den

        rho_new = (
            rho * (1 - phi)
            + rho_fl * phi
        )

        vp_new = np.sqrt(
            np.clip(
                (k_new + 4 / 3 * mu) / rho_new,
                0,
                None,
            )
        )

        vs_new = np.sqrt(
            np.clip(
                mu / rho_new,
                0,
                None,
            )
        )

        # =====================================
        # SAVE OUTPUTS
        # =====================================

        out[f"VP_{fluid}"] = vp_new
        out[f"VS_{fluid}"] = vs_new
        out[f"Rho_{fluid}"] = rho_new

        # impedances
        out[f"AI_{fluid}"] = vp_new * rho_new
        out[f"SI_{fluid}"] = vs_new * rho_new
        out[f"VPVS_{fluid}"] = np.where(
            vs_new > 0,
            vp_new / vs_new,
            np.nan
        )

        # elastic attributes
        out[f"MU_RHO_{fluid}"] = rho_new * vs_new**2 * MOD_SCALE

        out[f"LAMBDA_RHO_{fluid}"] = (
            rho_new
            * (vp_new**2 - 2 * vs_new**2)
            * MOD_SCALE
        )

        out[f"BULK_MOD_{fluid}"] = k_new

    return out