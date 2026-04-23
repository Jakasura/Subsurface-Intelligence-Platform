import numpy as np
import pandas as pd
import streamlit as st

from modules.frm.fluid_substitution import run_fluid_substitution
from .Debug.debug_frm_calc import debug_frm_calc
from utils.state_manager import set_result, add_column

def _safe_divide(a, b):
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

def _series_stats(s):

    if s is None:
        return None

    s = pd.to_numeric(s, errors="coerce")

    return {
        "mean": float(s.mean()) if not s.isna().all() else None,
        "min": float(s.min()) if not s.isna().all() else None,
        "max": float(s.max()) if not s.isna().all() else None,
        "n_null": int(s.isna().sum()),
    }

def _apply_fillna(df, method="None", depth_col=None):
    if method == "Forward Fill":
        return df.ffill()
    elif method == "Backward Fill":
        return df.bfill()
    elif method == "Interpolate":
        if depth_col and depth_col in df.columns:
            return (
                df
                .sort_values(depth_col)
                .set_index(depth_col)
                .interpolate()
                .reset_index()
            )
        return df.interpolate()
    return df

output_units = {

    "PR": "ratio",

    "AI": "m/s*g/cc",
    "SI": "m/s*g/cc",

    "VPVS": "ratio",

    "MU_RHO": "GPa",
    "SHEAR_MOD": "GPa",

    "LAMBDA_RHO": "GPa",
    "BULK_MOD": "GPa",
    "YOUNG_MOD": "GPa",

    "VP_WATER": "m/s",
    "VS_WATER": "m/s",
    "Rho_WATER": "g/cc",

    "AI_WATER": "m/s*g/cc",
    "SI_WATER": "m/s*g/cc",

    "VPVS_WATER": "ratio",

    "MU_RHO_WATER": "GPa",
    "LAMBDA_RHO_WATER": "GPa",
    "BULK_MOD_WATER": "GPa",

    "VP_OIL": "m/s",
    "VS_OIL": "m/s",
    "Rho_OIL": "g/cc",

    "AI_OIL": "m/s*g/cc",
    "SI_OIL": "m/s*g/cc",

    "VPVS_OIL": "ratio",

    "MU_RHO_OIL": "GPa",
    "LAMBDA_RHO_OIL": "GPa",
    "BULK_MOD_OIL": "GPa",

    "VP_GAS": "m/s",
    "VS_GAS": "m/s",
    "Rho_GAS": "g/cc",

    "AI_GAS": "m/s*g/cc",
    "SI_GAS": "m/s*g/cc",

    "VPVS_GAS": "ratio",

    "MU_RHO_GAS": "GPa",
    "LAMBDA_RHO_GAS": "GPa",
    "BULK_MOD_GAS": "GPa",

    "AI_DIFF_GAS_WATER": "m/s*g/cc",
    "VP_DIFF_GAS_WATER": "m/s",
}

def subtab_calc(
    df,
    vp_col,
    vs_col,
    rho_col,

    vp_input_type="Velocity",
    vp_unit="m/s",

    vs_input_type="Velocity",
    vs_unit="m/s",

    rho_unit="g/cc",
    phi_unit="fraction",

    selected_outputs=None,

    fillna_method="None",
    overwrite_existing=False,

    phi_col=None,
    depth_col=None,
    mode="elastic",
):

    if vp_col is None or vs_col is None or rho_col is None:
        raise ValueError("VP, VS, and Density curves must be selected.")

    out = df.copy()
    out = _apply_fillna(out, fillna_method, depth_col)

    from modules.frm.unit_conversion import (
        convert_velocity,
        convert_density,
        convert_porosity
    )

    vp = convert_velocity(out[vp_col], vp_input_type, vp_unit)
    vp = vp.replace([np.inf, -np.inf], np.nan)
    vs = convert_velocity(out[vs_col], vs_input_type, vs_unit)
    rho = convert_density(out[rho_col], rho_unit)

    new_cols = {}
    if selected_outputs is None:
        selected_outputs = []

    # =============================
    # ELASTIC
    # =============================
    if mode in ["elastic", "both"]:

        MOD_SCALE = 1e-6

        vpvs = _safe_divide(vp, vs)

        shear = vs**2 * rho * MOD_SCALE

        pr = None

        if "PR" in selected_outputs or "YOUNG_MOD" in selected_outputs:

            ratio_sq = vpvs**2

            pr = _safe_divide(
                ratio_sq - 2,
                2 * (ratio_sq - 1),
            )

            # stability clamp (physics valid range)
            pr = pr.clip(-0.25, 0.49)

        if "PR" in selected_outputs:
            new_cols["PR"] = pr

        if "AI" in selected_outputs:
            new_cols["AI"] = vp * rho

        if "SI" in selected_outputs:
            new_cols["SI"] = vs * rho

        if "VPVS" in selected_outputs:
            new_cols["VPVS"] = vpvs

        if "MU_RHO" in selected_outputs:
            new_cols["MU_RHO"] = shear

        if "SHEAR_MOD" in selected_outputs:
            new_cols["SHEAR_MOD"] = shear

        if "LAMBDA_RHO" in selected_outputs:

            new_cols["LAMBDA_RHO"] = (
                (vp**2 - 2 * vs**2)
                * rho
                * MOD_SCALE
            )

        if "BULK_MOD" in selected_outputs:

            new_cols["BULK_MOD"] = (
                (vp**2 - 4/3 * vs**2)
                * rho
                * MOD_SCALE
            )

        if "YOUNG_MOD" in selected_outputs:
            young = 2 * shear * (1 + pr)
            new_cols["YOUNG_MOD"] = young

    # =============================
    # FLUID SUB
    # =============================
    phi = None

    if mode in ["fluid", "both"]:

        if phi_col is None:
            raise ValueError(
                "Porosity curve required for fluid substitution"
            )

        phi = convert_porosity(out[phi_col], phi_unit)

        fluid_df = run_fluid_substitution(
            df=out,
            vp=vp,
            vs=vs,
            rho=rho,
            phi=phi,
        )

        fluid_cols = [
            c for c in fluid_df.columns
            if c not in out.columns
        ]

        for c in fluid_cols:

            if (
                c in out.columns
                and not overwrite_existing
            ):
                continue

            if (
                c in selected_outputs
                or mode == "both"
            ):
                new_cols[c] = fluid_df[c]

        if (
            "AI_GAS" in fluid_df
            and "AI_WATER" in fluid_df
            and (
                "AI_DIFF_GAS_WATER" in selected_outputs
                or mode == "both"
            )
        ):
            new_cols["AI_DIFF_GAS_WATER"] = (
                fluid_df["AI_GAS"]
                - fluid_df["AI_WATER"]
            )

        if (
            "VP_GAS" in fluid_df
            and "VP_WATER" in fluid_df
            and (
                "VP_DIFF_GAS_WATER" in selected_outputs
                or mode == "both"
            )
        ):
            new_cols["VP_DIFF_GAS_WATER"] = (
                fluid_df["VP_GAS"]
                - fluid_df["VP_WATER"]
            )

    # =============================
    # APPLY OUTPUT
    # =============================
    for col_name, series in new_cols.items():

        if (
            col_name in out.columns
            and not overwrite_existing
        ):
            continue

        unit = output_units.get(col_name, "unknown")

        actual_col = add_column(
            col_name,
            series,
            source="frm_rock_physics",
            unit=unit,          # 🔥 INI KUNCI
            overwrite=True
        )

        out[actual_col] = series

    generated_cols = list(new_cols.keys())

    # =============================
    # DEBUG OUTPUT
    # =============================
    debug = {}

    # =============================
    # DETECT PHI UNIT FROM DATA
    # =============================
    phi_unit_detected = None

    if phi_col is not None and phi is not None:

        phi_raw = pd.to_numeric(
            out[phi_col],
            errors="coerce"
        )

        if phi_raw.mean() > 1:
            phi_unit_detected = "%"
        else:
            phi_unit_detected = "fraction"


    # =============================
    # BUILD DEBUG DICT
    # =============================
    def _series_null_frac(s):

        if s is None:
            return None

        s = pd.to_numeric(s, errors="coerce")

        return float(s.isna().mean())


    debug = {

        # overlap QC
        "input_overlap_fraction": float(
            (vp.notna() & vs.notna() & rho.notna()).mean()
        ),

        "input_curve_nulls": {

            "vp_null_frac": _series_null_frac(vp),
            "vs_null_frac": _series_null_frac(vs),
            "rho_null_frac": _series_null_frac(rho),

            "phi_null_frac":
                _series_null_frac(phi)
                if phi is not None else None,
        },

        # range QC
        "range_check": {

            "vp_range": bool(1500 < vp.mean() < 6500),
            "vs_range": bool(500 < vs.mean() < 4000),
            "rho_range": bool(1.5 < rho.mean() < 3.0),
        },

        "physics_check": {},

        # =============================
        # UNIT INFO
        # =============================
        "unit_info": {

            "input_curves": {

                "vp_curve": vp_col,
                "vs_curve": vs_col,
                "rho_curve": rho_col,
                "phi_curve": phi_col,
            },

            "selected_units": {

                "vp_input_type": vp_input_type,
                "vp_unit": vp_unit,

                "vs_input_type": vs_input_type,
                "vs_unit": vs_unit,

                "rho_unit": rho_unit,

                "phi_unit": phi_unit,
            },

            "standard_units_after_conversion": {

                "vp": "m/s",
                "vs": "m/s",
                "rho": "g/cc",
                "phi": "fraction",
                "elastic_modulus": "GPa",
            },

            "value_stats_after_conversion": {

                "vp_mps": _series_stats(vp),
                "vs_mps": _series_stats(vs),
                "rho_gcc": _series_stats(rho),

                "phi_fraction":
                    _series_stats(phi)
                    if phi is not None else None,
            },

            "phi_detected_from_data": phi_unit_detected,
        }
    }

    debug["unit_info"]["output_units"] = {

        c: output_units.get(c, "unknown")
        for c in generated_cols
    }

    # =============================
    # DEFAULT ELASTIC OUTPUT UNITS
    # =============================
    DEFAULT_ELASTIC_UNITS = {

        "MU_RHO": "GPa",
        "SHEAR_MOD": "GPa",
        "LAMBDA_RHO": "GPa",
        "BULK_MOD": "GPa",
        "YOUNG_MOD": "GPa",
    }

    for k, v in DEFAULT_ELASTIC_UNITS.items():

        if k in generated_cols:

            debug["unit_info"]["output_units"].setdefault(
                k,
                v
            )

    # =============================
    # PHYSICS QC
    # =============================
    physics_check = {}
    valid_mask = vp.notna() & vs.notna() & rho.notna()
    shear_ref = None

    if "SHEAR_MOD" in new_cols:
        shear_ref = new_cols["SHEAR_MOD"]

    elif "MU_RHO" in new_cols:
        shear_ref = new_cols["MU_RHO"]


    # vp must be greater than vs
    physics_check["vp_gt_vs_fraction"] = float(
        (vp[valid_mask] > vs[valid_mask]).mean()
    )


    # =============================
    # BULK QC
    # =============================
    if "BULK_MOD" in new_cols:

        bulk = new_cols["BULK_MOD"]

        physics_check["bulk_positive_fraction"] = float(
            (bulk[valid_mask] > 0).mean()
        )

        # NEW sanity check (GPa scale)
        physics_check["bulk_mean_GPa"] = float(
            bulk.mean()
        )

        if shear_ref is not None:

            ratio = _safe_divide(
                bulk,
                shear_ref
            )

            physics_check["bulk_vs_shear_ratio_mean"] = float(
                ratio.mean()
            )

            physics_check[
                "bulk_shear_ratio_valid_fraction"
            ] = float(
                ((ratio > 0.5) & (ratio < 8)).mean()
            )

    # poisson ratio QC
    if "PR" in new_cols:

        pr_vals = new_cols["PR"]

        physics_check["pr_valid_fraction"] = float(
            ((pr_vals[valid_mask] > -0.25) & (pr_vals[valid_mask] < 0.5)).mean()
        )


    # porosity QC
    if phi is not None:

        physics_check["phi_range_valid_fraction"] = float(
            ((phi[valid_mask] >= 0) & (phi[valid_mask] <= 0.6)).mean()
        )


    debug["physics_check"] = physics_check


    # =============================
    # ADVANCED SETTINGS DEBUG
    # =============================
    debug["advanced_settings"] = {
        "depth_column": depth_col,
        "fillna_method": fillna_method,
        "overwrite_existing": overwrite_existing,
        "fillna_applied": fillna_method != "None",
        "row_count": int(len(out)),
    }

    debug["advanced_settings"]["fillna_impact"] = {
        "vp_null_before": _series_null_frac(df[vp_col]),
        "vp_null_after": _series_null_frac(out[vp_col]),

        "vs_null_before": _series_null_frac(df[vs_col]),
        "vs_null_after": _series_null_frac(out[vs_col]),

        "rho_null_before": _series_null_frac(df[rho_col]),
        "rho_null_after": _series_null_frac(out[rho_col]),
    }

    # =============================
    # OVERLAP DEPTH WINDOW QC
    # =============================
    try:
        overlap_df = out[[vp_col, vs_col, rho_col]].dropna()

        debug["advanced_settings"]["overlap_depth_window"] = {
            "overlap_index_min": overlap_df.index.min() if not overlap_df.empty else None,
            "overlap_index_max": overlap_df.index.max() if not overlap_df.empty else None,
            "overlap_n_rows": len(overlap_df),
            "overlap_fraction": len(overlap_df) / len(out) if len(out) else None,
        }

    except Exception as e:
        debug["advanced_settings"]["overlap_depth_window"] = {
            "error": str(e)
        }

    # ==========================================================
    # CALL DEBUG
    # ==========================================================
    debug_frm_calc(
        df=out,
        generated_cols=generated_cols,
        vp=vp,
        vs=vs,
        rho=rho,
        phi=phi,
        debug_dict=debug,
        name=f"FRM_{mode.upper()}"
    )
    set_result("frm", "debug_dict", debug)
    return out, generated_cols