import numpy as np
import pandas as pd


def _safe_divide(a, b):
    a = pd.to_numeric(a, errors="coerce")
    b = pd.to_numeric(b, errors="coerce")
    out = pd.Series(np.nan, index=a.index, dtype=float)

    mask = b.notna() & (b != 0)
    out.loc[mask] = a.loc[mask] / b.loc[mask]
    return out


def _apply_fillna(df, method):
    out = df.copy()

    if method == "Forward Fill":
        out = out.ffill()
    elif method == "Backward Fill":
        out = out.bfill()
    elif method == "Interpolate":
        out = out.interpolate()

    return out


def add_rock_physics_curves(
    df,
    vp_col,
    vs_col,
    rho_col,
    selected_outputs,
    fillna_method="None",
    overwrite_existing=False,
):
    out = df.copy()
    out = _apply_fillna(out, fillna_method)

    if vp_col is None or vs_col is None or rho_col is None:
        raise ValueError("VP, VS, and Density curves must be selected.")

    vp = pd.to_numeric(out[vp_col], errors="coerce")
    vs = pd.to_numeric(out[vs_col], errors="coerce")
    rho = pd.to_numeric(out[rho_col], errors="coerce")

    new_cols = {}

    if "AI" in selected_outputs:
        new_cols["AI"] = vp * rho

    if "SI" in selected_outputs:
        new_cols["SI"] = vs * rho

    if "VPVS" in selected_outputs:
        new_cols["VPVS"] = _safe_divide(vp, vs)

    if "PR" in selected_outputs:
        vpvs = _safe_divide(vp, vs)
        ratio_sq = vpvs ** 2
        pr = (ratio_sq - 2) / (2 * (ratio_sq - 1))
        pr = pr.where(np.isfinite(pr), np.nan)
        new_cols["PR"] = pr

    if "MU_RHO" in selected_outputs:
        new_cols["MU_RHO"] = (vs ** 2) * rho

    if "LAMBDA_RHO" in selected_outputs:
        new_cols["LAMBDA_RHO"] = ((vp ** 2) - 2 * (vs ** 2)) * rho

    if "SHEAR_MOD" in selected_outputs:
        new_cols["SHEAR_MOD"] = rho * (vs ** 2)

    if "BULK_MOD" in selected_outputs:
        new_cols["BULK_MOD"] = rho * ((vp ** 2) - (4.0 / 3.0) * (vs ** 2))

    if "YOUNG_MOD" in selected_outputs:
        num = rho * (vs ** 2) * (3 * (vp ** 2) - 4 * (vs ** 2))
        den = (vp ** 2) - (vs ** 2)
        young = pd.Series(np.nan, index=out.index, dtype=float)
        mask = den.notna() & (den != 0)
        young.loc[mask] = num.loc[mask] / den.loc[mask]
        new_cols["YOUNG_MOD"] = young

    for col_name, series in new_cols.items():
        if col_name in out.columns and not overwrite_existing:
            continue
        out[col_name] = series

    generated_cols = [
        c for c in new_cols.keys()
        if (c in out.columns)
    ]

    return out, generated_cols