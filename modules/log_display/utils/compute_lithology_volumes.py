import numpy as np
import pandas as pd
from scipy.optimize import minimize
from utils.state_manager import get_masked_df


def _clamp(series, low=0.0, high=1.0):
    return np.clip(series, low, high)


def _safe_rolling(series: pd.Series, window: int):
    if window <= 1:
        return series
    return series.rolling(window=window, min_periods=1, center=True).mean()


def _safe_norm(value, vmin, vmax, default=np.nan):
    if pd.isna(value):
        return default
    denom = vmax - vmin
    if abs(denom) < 1e-12:
        return default
    return (value - vmin) / denom


def compute_lithology_volumes(
    df: pd.DataFrame,
    depth_col: str,
    rhob_col: str,
    nphi_col: str,
    gr_col: str,
    dt_col: str = None,
    rt_col: str = None,
    fluid_density: float = 1.0,
    gr_clean: float = 30.0,
    gr_shale: float = 120.0,
    smoothing_window: int = 5,
    classification_mode: str = "enhanced",
):
    # df = get_masked_df()
    out = df.copy()

    if depth_col == "__DEPTH_INDEX__":
        depth = pd.to_numeric(out.index, errors="coerce")
    elif depth_col in out.columns:
        depth = pd.to_numeric(out[depth_col], errors="coerce")
    elif "DEPTH" in out.columns:
        depth = pd.to_numeric(out["DEPTH"], errors="coerce")
    else:
        depth = pd.to_numeric(out.index, errors="coerce")

    rhob = pd.to_numeric(out[rhob_col], errors="coerce")
    nphi = pd.to_numeric(out[nphi_col], errors="coerce")
    gr = pd.to_numeric(out[gr_col], errors="coerce")

    # auto-detect neutron porosity unit
    nphi_nonnull = nphi.dropna()
    if not nphi_nonnull.empty:
        nphi_median = nphi_nonnull.median()
        if nphi_median > 1.5:
            print("[INFO] NPHI detected as percent, converting to fraction.")
            nphi = nphi / 100.0

    dt = pd.to_numeric(out[dt_col], errors="coerce") if dt_col else pd.Series(np.nan, index=out.index)
    rt = pd.to_numeric(out[rt_col], errors="coerce") if rt_col else pd.Series(np.nan, index=out.index)


    print("\n[INPUT RAW DEBUG]")
    print("RHOB col:", rhob_col)
    print("NPHI col:", nphi_col)
    print("GR col:", gr_col)

    print("RHOB raw count:", rhob.notna().sum())
    print("NPHI raw count:", nphi.notna().sum())
    print("GR raw count:", gr.notna().sum())

    if rhob.notna().any():
        print("RHOB min/max:", rhob.min(), rhob.max())

    if nphi.notna().any():
        print("NPHI min/max:", nphi.min(), nphi.max())
        print("NPHI median:", nphi.median())

    if gr.notna().any():
        print("GR min/max:", gr.min(), gr.max())

    # ---------------------------------
    # 1) Basic cleanup
    # ---------------------------------
    nphi = nphi.where((nphi > -0.15) & (nphi < 0.80))
    rhob = rhob.where((rhob > 1.00) & (rhob < 3.20))
    gr = gr.where((gr >= 0.0) & (gr <= 300.0))

    if dt_col:
        dt = dt.where((dt > 20) & (dt < 300))
    if rt_col:
        rt = rt.where(rt > 0)

    print("\n[POST CLEANUP DEBUG]")
    print("RHOB clean count:", rhob.notna().sum())
    print("NPHI clean count:", nphi.notna().sum())
    print("GR clean count:", gr.notna().sum())

    # ---------------------------------
    # 2) Shale indicator from GR
    # ---------------------------------
    denom_gr = max(gr_shale - gr_clean, 1e-6)
    vsh = (gr - gr_clean) / denom_gr
    vsh = pd.Series(_clamp(vsh, 0.0, 1.0), index=out.index)
    vsh = _safe_rolling(vsh, smoothing_window)

    # ---------------------------------
    # 3) Matrix density estimate
    # ---------------------------------
    denom = (1.0 - nphi).replace(0, np.nan)
    rho_ma_est = (rhob - (nphi * fluid_density)) / denom
    rho_ma_est = rho_ma_est.where((rho_ma_est > 2.2) & (rho_ma_est < 3.2))
    rho_ma_est = _safe_rolling(rho_ma_est, smoothing_window)

    # ---------------------------------
    # 4) Porosity estimate
    # ---------------------------------
    rho_ma_fallback = rho_ma_est.fillna(2.71)
    phi_d = (rho_ma_fallback - rhob) / (rho_ma_fallback - fluid_density)
    phi_d = pd.Series(_clamp(phi_d, 0.0, 0.35), index=out.index)

    phi_n = pd.Series(_clamp(nphi, 0.0, 0.35), index=out.index)

    phit = (phi_d + phi_n) / 2.0
    phit = _safe_rolling(phit, smoothing_window)
    phit = pd.Series(_clamp(phit, 0.0, 0.35), index=out.index)

    # ---------------------------------
    # 5) Mineral properties
    # ---------------------------------
    mineral_props = {
        "ILLITE":   {"rhob": 2.52, "nphi": 0.247,   "gr": 160.0, "dt": 120.0},
        "QUARTZ":   {"rhob": 2.65, "nphi": -0.035,  "gr": 1.0,   "dt": 55.5},
        "CALCITE":  {"rhob": 2.71, "nphi": 0.000,   "gr": 11.0,  "dt": 47.5},
        "DOLO":     {"rhob": 2.85, "nphi": 0.04,    "gr": 8.0,   "dt": 43.5},
        "FLUID":    {"rhob": fluid_density, "nphi": 1.0, "gr": 0.0, "dt": 189.0},
    }

    minerals = ["ILLITE", "QUARTZ", "CALCITE", "DOLO"]

    vol_illite = []
    vol_quartz = []
    vol_calcite = []
    vol_dolo = []

    rhob_theoretical = []
    nphi_theoretical = []
    gr_theoretical = []
    dt_theoretical = []
    total_error = []
    confidence = []
    lithology = []

    # ---------------------------------
    # 6) Optimization per depth sample
    # ---------------------------------
    for idx in out.index:
        rh = rhob.loc[idx]
        npi = nphi.loc[idx]
        grv = gr.loc[idx]
        dtv = dt.loc[idx] if dt_col else np.nan
        rtv = rt.loc[idx] if rt_col else np.nan
        phi = phit.loc[idx]
        vsh_i = vsh.loc[idx]

        if pd.isna(rh) or pd.isna(npi) or pd.isna(grv) or pd.isna(phi):
            vol_illite.append(np.nan)
            vol_quartz.append(np.nan)
            vol_calcite.append(np.nan)
            vol_dolo.append(np.nan)
            rhob_theoretical.append(np.nan)
            nphi_theoretical.append(np.nan)
            gr_theoretical.append(np.nan)
            dt_theoretical.append(np.nan)
            total_error.append(np.nan)
            confidence.append(0.0)
            lithology.append("Unknown")
            continue

        solid_fraction = max(1.0 - phi, 1e-6)

        # illite target from GR as soft guide, not hard assignment
        illite_target_bulk = np.clip(vsh_i * 0.65, 0.0, 0.85)
        illite_target_solid = np.clip(illite_target_bulk / solid_fraction, 0.0, 0.95)

        def objective(x):
            ill, qz, cal, dol = x

            rh_theo = (
                solid_fraction * (
                    ill * mineral_props["ILLITE"]["rhob"] +
                    qz  * mineral_props["QUARTZ"]["rhob"] +
                    cal * mineral_props["CALCITE"]["rhob"] +
                    dol * mineral_props["DOLO"]["rhob"]
                ) + phi * mineral_props["FLUID"]["rhob"]
            )

            np_theo = (
                solid_fraction * (
                    ill * mineral_props["ILLITE"]["nphi"] +
                    qz  * mineral_props["QUARTZ"]["nphi"] +
                    cal * mineral_props["CALCITE"]["nphi"] +
                    dol * mineral_props["DOLO"]["nphi"]
                ) + phi * mineral_props["FLUID"]["nphi"]
            )

            gr_theo = (
                solid_fraction * (
                    ill * mineral_props["ILLITE"]["gr"] +
                    qz  * mineral_props["QUARTZ"]["gr"] +
                    cal * mineral_props["CALCITE"]["gr"] +
                    dol * mineral_props["DOLO"]["gr"]
                )
            )

            err_rhob = (_safe_norm(rh, 1.9, 3.0, 0.0) - _safe_norm(rh_theo, 1.9, 3.0, 0.0)) ** 2
            err_nphi = (_safe_norm(npi, -0.05, 0.60, 0.0) - _safe_norm(np_theo, -0.05, 0.60, 0.0)) ** 2
            err_gr = (_safe_norm(grv, 0.0, 150.0, 0.0) - _safe_norm(gr_theo, 0.0, 150.0, 0.0)) ** 2

            err = err_rhob + err_nphi + err_gr

            # soft penalty toward GR-based shale estimate
            err += 0.15 * (ill - illite_target_solid) ** 2

            if dt_col and classification_mode == "enhanced" and not pd.isna(dtv):
                dt_theo_local = (
                    solid_fraction * (
                        ill * mineral_props["ILLITE"]["dt"] +
                        qz  * mineral_props["QUARTZ"]["dt"] +
                        cal * mineral_props["CALCITE"]["dt"] +
                        dol * mineral_props["DOLO"]["dt"]
                    ) + phi * mineral_props["FLUID"]["dt"]
                )
                err_dt = (_safe_norm(dtv, 40.0, 180.0, 0.0) - _safe_norm(dt_theo_local, 40.0, 180.0, 0.0)) ** 2
                err += 0.20 * err_dt

            if rt_col and classification_mode == "enhanced" and not pd.isna(rtv):
                log_rt = np.log10(max(rtv, 1e-6))
                rt_norm = np.clip((log_rt - 0.2) / 1.8, 0.0, 1.0)

                clean_fraction = qz + cal + dol
                shale_penalty = (1.0 - rt_norm) * max(clean_fraction - 0.85, 0.0) ** 2
                clean_bonus_penalty = rt_norm * max(ill - 0.60, 0.0) ** 2

                err += 0.08 * shale_penalty
                err += 0.08 * clean_bonus_penalty

            return err

        constraints = [
            {"type": "eq", "fun": lambda x: np.sum(x) - 1.0}
        ]
        bounds = [(0.0, 1.0)] * 4

        x0 = np.array([
            min(max(illite_target_solid, 0.05), 0.70),
            0.35,
            0.20,
            0.15
        ], dtype=float)
        x0 = x0 / x0.sum()

        try:
            result = minimize(
                objective,
                x0=x0,
                bounds=bounds,
                constraints=constraints,
                method="SLSQP",
                options={"maxiter": 300, "ftol": 1e-8}
            )

            if result.success:
                ill, qz, cal, dol = result.x
            else:
                ill, qz, cal, dol = x0

        except Exception:
            ill, qz, cal, dol = x0

        v_ill = ill * solid_fraction
        v_qz = qz * solid_fraction
        v_cal = cal * solid_fraction
        v_dol = dol * solid_fraction

        rh_theo = (
            v_ill * mineral_props["ILLITE"]["rhob"] +
            v_qz  * mineral_props["QUARTZ"]["rhob"] +
            v_cal * mineral_props["CALCITE"]["rhob"] +
            v_dol * mineral_props["DOLO"]["rhob"] +
            phi   * mineral_props["FLUID"]["rhob"]
        )

        np_theo = (
            v_ill * mineral_props["ILLITE"]["nphi"] +
            v_qz  * mineral_props["QUARTZ"]["nphi"] +
            v_cal * mineral_props["CALCITE"]["nphi"] +
            v_dol * mineral_props["DOLO"]["nphi"] +
            phi   * mineral_props["FLUID"]["nphi"]
        )

        gr_theo = (
            v_ill * mineral_props["ILLITE"]["gr"] +
            v_qz  * mineral_props["QUARTZ"]["gr"] +
            v_cal * mineral_props["CALCITE"]["gr"] +
            v_dol * mineral_props["DOLO"]["gr"]
        )

        dt_theo_val = np.nan
        if dt_col:
            dt_theo_val = (
                v_ill * mineral_props["ILLITE"]["dt"] +
                v_qz  * mineral_props["QUARTZ"]["dt"] +
                v_cal * mineral_props["CALCITE"]["dt"] +
                v_dol * mineral_props["DOLO"]["dt"] +
                phi   * mineral_props["FLUID"]["dt"]
            )

        err_val = objective([ill, qz, cal, dol])

        vols = {
            "Shale": v_ill,
            "Sandstone": v_qz,
            "Limestone": v_cal,
            "Dolomite": v_dol,
        }
        dominant = max(vols, key=vols.get)

        sorted_bulk = sorted(vols.values(), reverse=True)
        conf = np.clip(sorted_bulk[0] - sorted_bulk[1], 0.0, 1.0)

        vol_illite.append(v_ill)
        vol_quartz.append(v_qz)
        vol_calcite.append(v_cal)
        vol_dolo.append(v_dol)

        rhob_theoretical.append(rh_theo)
        nphi_theoretical.append(np_theo)
        gr_theoretical.append(gr_theo)
        dt_theoretical.append(dt_theo_val)
        total_error.append(err_val)
        confidence.append(conf)
        lithology.append(dominant)

    # ---------------------------------
    # 7) Save outputs
    # ---------------------------------
    out["DEPTH_PLOT"] = depth
    out["VSH"] = vsh
    out["RHO_MA_EST"] = rho_ma_est

    out["PHID"] = phi_d
    out["PHIT"] = phit

    out["VOL_ILLITE"] = pd.Series(vol_illite, index=out.index)
    out["VOL_QUARTZ"] = pd.Series(vol_quartz, index=out.index)
    out["VOL_CALCITE"] = pd.Series(vol_calcite, index=out.index)
    out["VOL_DOLO"] = pd.Series(vol_dolo, index=out.index)

    out["LITHOLOGY"] = pd.Series(lithology, index=out.index)
    out["CONFIDENCE"] = pd.Series(confidence, index=out.index)

    out["RHOB_THEORETICAL"] = pd.Series(rhob_theoretical, index=out.index)
    out["NPHI_THEORETICAL"] = pd.Series(nphi_theoretical, index=out.index)
    out["GR_THEORETICAL"] = pd.Series(gr_theoretical, index=out.index)
    out["DT_THEORETICAL"] = pd.Series(dt_theoretical, index=out.index)
    out["MODEL_ERROR"] = pd.Series(total_error, index=out.index)

    out["DEBUG_VSH"] = vsh
    out["DEBUG_RHO_MA_EST"] = rho_ma_est
    out["DEBUG_SOLID_FRACTION"] = 1.0 - phit
    out["DEBUG_RHOB_INPUT"] = rhob
    out["DEBUG_NPHI_INPUT"] = nphi
    out["DEBUG_GR_INPUT"] = gr

    print("\n[LITH CALC DEBUG]")
    print("Rows:", len(out))
    print("Depth non-null:", depth.notna().sum())
    print("RHOB non-null:", rhob.notna().sum())
    print("NPHI non-null:", nphi.notna().sum())
    print("GR non-null:", gr.notna().sum())
    print("PHIT non-null:", out["PHIT"].notna().sum())
    print("VOL_ILLITE non-null:", out["VOL_ILLITE"].notna().sum())
    print("VOL_QUARTZ non-null:", out["VOL_QUARTZ"].notna().sum())
    print("VOL_CALCITE non-null:", out["VOL_CALCITE"].notna().sum())
    print("VOL_DOLO non-null:", out["VOL_DOLO"].notna().sum())
    print(out[[
        "PHIT", "VOL_ILLITE", "VOL_QUARTZ", "VOL_CALCITE", "VOL_DOLO", "LITHOLOGY"
    ]].head(20).to_string())

    return out