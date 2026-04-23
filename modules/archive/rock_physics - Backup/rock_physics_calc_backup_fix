import numpy as np
import pandas as pd


def _safe_divide(a, b):
    """Divide two series safely, return NaN if b is 0 or NaN"""
    # Convert to series if not already
    if not isinstance(a, pd.Series):
        a = pd.Series(a)
    if not isinstance(b, pd.Series):
        b = pd.Series(b)

    a = pd.to_numeric(a, errors="coerce")
    b = pd.to_numeric(b, errors="coerce")

    mask = b.notna() & (b != 0)
    out = pd.Series(np.nan, index=a.index, dtype=float)
    out.loc[mask] = a.loc[mask] / b.loc[mask]
    return out


def _apply_fillna(df, method="None"):
    """Fill NaN values with specified method"""
    valid_methods = ["None", "Forward Fill", "Backward Fill", "Interpolate"]
    if method not in valid_methods:
        raise ValueError(f"Invalid fillna method: {method}")

    if method == "Forward Fill":
        return df.ffill()
    elif method == "Backward Fill":
        return df.bfill()
    elif method == "Interpolate":
        return df.interpolate()
    return df


def add_rock_physics_curves(
    df,
    vp_col,
    vs_col,
    rho_col,
    selected_outputs,
    fillna_method="None",
    overwrite_existing=False,
):
    if vp_col is None or vs_col is None or rho_col is None:
        raise ValueError("VP, VS, and Density curves must be selected.")

    out = df.copy()
    out = _apply_fillna(out, fillna_method)

    # Convert to numeric
    vp = pd.to_numeric(out[vp_col], errors="coerce")
    vs = pd.to_numeric(out[vs_col], errors="coerce")
    rho = pd.to_numeric(out[rho_col], errors="coerce")

    # Validasi fisika
    if (vp <= 0).any() or (vs <= 0).any() or (rho <= 0).any():
        print("Warning: VP, VS, or RHO contains non-positive values. Results may be invalid.")

    new_cols = {}

    # Precompute VP/VS ratio
    vpvs = _safe_divide(vp, vs)

    if "AI" in selected_outputs:
        new_cols["AI"] = vp * rho

    if "SI" in selected_outputs:
        new_cols["SI"] = vs * rho

    if "VPVS" in selected_outputs:
        new_cols["VPVS"] = vpvs

    if "PR" in selected_outputs:
        ratio_sq = vpvs ** 2
        pr = _safe_divide(ratio_sq - 2, 2 * (ratio_sq - 1))
        new_cols["PR"] = pr

    if "MU_RHO" in selected_outputs or "SHEAR_MOD" in selected_outputs:
        shear = vs ** 2 * rho
        if "MU_RHO" in selected_outputs:
            new_cols["MU_RHO"] = shear
        if "SHEAR_MOD" in selected_outputs:
            new_cols["SHEAR_MOD"] = shear

    if "LAMBDA_RHO" in selected_outputs:
        new_cols["LAMBDA_RHO"] = (vp ** 2 - 2 * vs ** 2) * rho

    if "BULK_MOD" in selected_outputs:
        new_cols["BULK_MOD"] = (vp ** 2 - 4/3 * vs ** 2) * rho

    if "YOUNG_MOD" in selected_outputs:
        num = 3 * shear + new_cols.get("LAMBDA_RHO", (vp ** 2 - 2 * vs ** 2) * rho)
        den = 1  # formula: Young = 2*mu*(1+nu) -> simplified
        # vectorized
        young = 2 * shear * (1 + _safe_divide(new_cols.get("PR", pr), 1))
        new_cols["YOUNG_MOD"] = young

    # Apply new columns with overwrite check
    for col_name, series in new_cols.items():
        if col_name in out.columns and not overwrite_existing:
            print(f"Skipping existing column: {col_name}")
            continue
        out[col_name] = series

    generated_cols = [c for c in new_cols.keys() if c in out.columns]
    return out, generated_cols