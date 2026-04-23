# modules/geomech_core.py
# modules/geomech_core.py
import numpy as np
import pandas as pd
import streamlit as st

# ======================================================
# BASIC HELPERS
# ======================================================

def _to_numpy(x):
    return np.asarray(x, dtype=float)

def _sort_by_depth(depth_m, *arrays):
    idx = np.argsort(depth_m)
    return (depth_m[idx],) + tuple(a[idx] for a in arrays)
    
def clamp(arr, vmin, vmax):
    return np.clip(arr, vmin, vmax)


# ======================================================
# UNIT & DEPTH HANDLING
# ======================================================
def depth_to_meter(depth, unit="m"):
    """
    Convert depth array to meters safely.

    Parameters
    ----------
    depth : array-like
        Depth values.
    unit : str
        "m" or "ft"

    Returns
    -------
    np.ndarray
        Depth in meters.
    """
    if depth is None:
        return np.array([], dtype=float)

    depth = np.asarray(depth, dtype=float)

    # handle empty array
    if depth.size == 0:
        return np.array([], dtype=float)

    # handle all-NaN array
    if np.all(np.isnan(depth)):
        return np.full(depth.shape, np.nan, dtype=float)

    # optional QC: warn only if there are valid values
    valid_min = np.nanmin(depth)
    if valid_min < 0:
        depth = depth.copy()
        # boleh pilih: clip atau biarkan
        # depth = np.where(depth < 0, np.nan, depth)

    unit = str(unit).strip().lower()
    if unit in ["m", "meter", "meters"]:
        return depth
    elif unit in ["ft", "feet"]:
        return depth * 0.3048
    else:
        raise ValueError(f"Unsupported depth unit: {unit}")

def rhob_to_kgm3(rhob, unit="kg/m3"):
    rhob = np.asarray(rhob, dtype=float)
    unit = str(unit).lower()

    if unit in ["g/cc", "gcc"]:
        return rhob * 1000.0
    elif unit in ["kg/m3", "kgm3"]:
        return rhob
    elif unit in ["lb/ft3", "lb/ft^3"]:
        return rhob * 16.0185
    else:
        raise ValueError(f"Unknown RHOB unit: {unit}")

def mpa_to_psi(p_mpa):
    return p_mpa * 145.038

def m_to_ft(z_m):
    return z_m * 3.28084


def pressure_to_mudweight_ppg(pressure_mpa, depth_m):
    """
    Convert pressure (MPa) to equivalent mud weight (ppg).

    Parameters
    ----------
    pressure_mpa : array-like
        Pressure in MPa
    depth_m : array-like
        Depth in meters

    Returns
    -------
    np.ndarray
        Mud weight in ppg
    """
    pressure_mpa = np.asarray(pressure_mpa, dtype=float)
    depth_m = np.asarray(depth_m, dtype=float)

    # invalid depth handling
    invalid = (depth_m <= 1.0) | (~np.isfinite(depth_m)) | (~np.isfinite(pressure_mpa))

    rho_kgm3 = np.full_like(pressure_mpa, np.nan)

    valid = ~invalid
    rho_kgm3[valid] = pressure_mpa[valid] * 1e6 / (9.81 * depth_m[valid])

    # convert kg/m3 → ppg
    mw_ppg = rho_kgm3 * 0.008345

    return mw_ppg
    
# def pressure_to_mudweight_ppg(pressure_mpa, depth_m):
    # pressure_mpa = np.asarray(pressure_mpa, dtype=float)
    # depth_m = np.asarray(depth_m, dtype=float)

    # valid = (
        # (depth_m > 1.0) &
        # (pressure_mpa > 0) &
        # np.isfinite(depth_m) &
        # np.isfinite(pressure_mpa)
    # )

    # mw_ppg = np.full_like(pressure_mpa, np.nan)

    # mw_ppg[valid] = (
        # pressure_mpa[valid] * 1e6 /
        # (9.81 * depth_m[valid])
    # ) * 0.008345

    # return mw_ppg

# def fracture_mw_ppg(pp, sv, depth, k=0.9):
    # """
    # Compute mud weight (ppg) for fracture pressure
    # """
    # pf = tensile_pressure(pp, sv, k)
    # return pressure_to_mudweight_ppg(pf, depth)


def fracture_mw_ppg(pp, shmin, shmax, depth):
    pf = tensile_pressure(pp, shmin, shmax)
    return pressure_to_mudweight_ppg(pf, depth)

def pressure_to_mud_weight_sg(pressure_mpa):
    return pressure_mpa / 0.00981



# ======================================================
# NORMAL COMPACTION TREND (DENSITY)
# Athy (1930)
# ======================================================
def calculate_rhob_normal(depth, depth_unit="m", rho0=1900, rho_matrix=2650, k=5e-4):
    depth_m = depth_to_meter(depth, depth_unit)
    return rho_matrix - (rho_matrix - rho0) * np.exp(-k * depth_m)


# ======================================================
# VERTICAL STRESS (Sv)
# ======================================================
def calculate_vertical_stress_backup(rhob, depth, rhob_unit="kg/m3", depth_unit="auto", g=9.81):
    depth_m = depth_to_meter(depth, depth_unit)
    rhob = rhob_to_kgm3(rhob, rhob_unit)

    # sorting
    depth_s, rhob_s = _sort_by_depth(depth_m, rhob)

    rhob_s = np.where(rhob_s > 0, rhob_s, np.nan)

    # dz = np.gradient(depth_s)
    dz = np.diff(depth_s)
    dz = np.insert(dz, 0, dz[0])  # repeat first spacing

    sv_pa = np.nancumsum(rhob_s * g * dz)

    st.write("dz stats:",
        np.nanmin(dz),
        np.nanmax(dz),
        np.nanmean(dz)
    )

    st.write("Valid dz count:", np.sum(np.isfinite(dz)))
    st.write("Valid rhob count:", np.sum(np.isfinite(rhob_s)))

    return sv_pa / 1e6  # MPa

# ======================================================
# VERTICAL STRESS (Sv)
# ======================================================
def calculate_vertical_stress(rhob, depth, rhob_unit="kg/m3", depth_unit="auto", g=9.81):
    depth_m = depth_to_meter(depth, depth_unit)
    rhob = rhob_to_kgm3(rhob, rhob_unit)

    # sorting
    depth_s, rhob_s = _sort_by_depth(depth_m, rhob)

    valid = np.isfinite(depth_s) & np.isfinite(rhob_s)
    depth_v = depth_s[valid]
    rhob_v = rhob_s[valid]

    # 🔥 INTERPOLATE TO FULL DEPTH GRID
    rhob_i = np.interp(depth_s, depth_v, rhob_v)

    # dz = np.gradient(depth_s)
    dz = np.gradient(depth_s)
    mask = np.isfinite(rhob_i) & np.isfinite(dz)
    rhob_i = rhob_i[mask]
    dz = dz[mask]

    sv_pa = np.nancumsum(rhob_i * g * dz)

    st.write("dz stats:",
        np.nanmin(dz),
        np.nanmax(dz),
        np.nanmean(dz)
    )

    st.write("Valid dz count:", np.sum(np.isfinite(dz)))
    st.write("Valid rhob count:", np.sum(np.isfinite(rhob_i)))

    Pa = rhob_i * 9.81 * depth_m
    st.write("SV in Pa min/max:", np.min(Pa), np.max(Pa))
    # st.write("SV in MPa:", Pa/1e6)

    return sv_pa / 1e6  # MPa

def calculate_vertical_stress_backupa(rhob, depth, rhob_unit="kg/m3", depth_unit="m", g=9.81):

    depth_m = depth_to_meter(depth, depth_unit)
    rhob = rhob_to_kgm3(rhob, rhob_unit)

    # sort
    idx = np.argsort(depth_m)
    depth_m = depth_m[idx]
    rhob = rhob[idx]

    # clean
    valid = np.isfinite(depth_m) & np.isfinite(rhob)
    depth_m = depth_m[valid]
    rhob = rhob[valid]

    # uniform grid (IMPORTANT FIX)
    depth_grid = np.linspace(depth_m.min(), depth_m.max(), len(depth_m))

    rhob_i = np.interp(depth_grid, depth_m, rhob)

    dz = np.gradient(depth_grid)

    sv_pa = np.cumsum(rhob_i * g * dz)

    # anchor correction (VERY IMPORTANT)
    sv_pa -= sv_pa[0]

    return sv_pa / 1e6

# def calculate_vertical_stress(
    # rhob,
    # depth,
    # rhob_unit="kg/m3",
    # depth_unit="auto",
    # g=9.81
# ):
    # depth_m = depth_to_meter(depth, depth_unit)
    # rhob = rhob_to_kgm3(rhob, rhob_unit)

    # # sort original logs
    # idx = np.argsort(depth_m)
    # depth_m = np.array(depth_m)[idx]
    # rhob = np.array(rhob)[idx]

    # # full valid mask
    # valid = np.isfinite(depth_m) & np.isfinite(rhob)
    # depth_v = depth_m[valid]
    # rhob_v = rhob[valid]

    # # 🔥 build FULL reference grid (IMPORTANT)
    # depth_grid = depth_m   # KEEP ORIGINAL LENGTH (9073)

    # # interpolate density to full grid
    # rhob_i = np.interp(depth_grid, depth_v, rhob_v)

    # # compute dz on same grid
    # dz = np.gradient(depth_grid)

    # # force cleanup
    # mask = np.isfinite(rhob_i) & np.isfinite(dz)
    # rhob_i = rhob_i[mask]
    # dz = dz[mask]
    # depth_grid = depth_grid[mask]

    # sv_pa = np.cumsum(rhob_i * g * dz)

    # # normalize
    # sv_pa = sv_pa - sv_pa[0]

    # st.write("dz stats:",
        # np.nanmin(dz),
        # np.nanmax(dz),
        # np.nanmean(dz)
    # )

    # st.write("Valid dz count:", np.sum(np.isfinite(dz)))
    # st.write("Valid rhob count:", np.sum(np.isfinite(rhob_i)))

    # return sv_pa / 1e6, depth_grid

# def calculate_vertical_stress(
    # rhob,
    # depth,
    # rhob_unit="kg/m3",
    # depth_unit="auto",
    # g=9.81
# ):
    # depth_m = depth_to_meter(depth, depth_unit)
    # rhob = rhob_to_kgm3(rhob, rhob_unit)

    # # ============================
    # # SORT BY DEPTH
    # # ============================
    # depth_s, rhob_s = _sort_by_depth(depth_m, rhob)

    # # ============================
    # # VALID MASK
    # # ============================
    # valid = np.isfinite(depth_s) & np.isfinite(rhob_s)
    # depth_v = depth_s[valid]
    # rhob_v = rhob_s[valid]

    # if len(depth_v) < 2:
        # raise ValueError("Not enough valid density/depth points")

    # # ============================
    # # BUILD UNIFORM GRID (IMPORTANT FIX)
    # # ============================
    # depth_grid = np.linspace(depth_v.min(), depth_v.max(), len(depth_v))

    # # interpolate density onto uniform grid
    # rhob_i = np.interp(depth_grid, depth_v, rhob_v)

    # # ============================
    # # COMPUTE DZ ON SAME GRID
    # # ============================
    # dz = np.gradient(depth_grid)

    # # safety mask
    # mask = np.isfinite(rhob_i) & np.isfinite(dz)
    # rhob_i = rhob_i[mask]
    # dz = dz[mask]

    # # ============================
    # # INTEGRATION (SV)
    # # ============================
    # sv_pa = np.cumsum(rhob_i * g * dz)

    # # debug
    # import streamlit as st
    # st.write("dz stats:", float(np.nanmin(dz)), float(np.nanmax(dz)), float(np.nanmean(dz)))
    # st.write("Valid dz count:", int(np.sum(np.isfinite(dz))))
    # st.write("Valid rhob count:", int(np.sum(np.isfinite(rhob_i))))

    # return sv_pa / 1e6  # MPa

def calculate_vertical_stress_old(rhob, depth, rhob_unit="kg/m3", depth_unit="auto", g=9.81):
    depth_m = depth_to_meter(depth, depth_unit)
    rhob = rhob_to_kgm3(rhob, rhob_unit)

    depth_s, rhob_s = _sort_by_depth(depth_m, rhob)

    valid = np.isfinite(depth_s) & np.isfinite(rhob_s)
    depth_v = depth_s[valid]
    rhob_v = rhob_s[valid]

    if len(depth_v) < 2:
        raise ValueError("Not enough data")

    # 🔥 KEY FIX: KEEP ORIGINAL GRID
    dz = np.gradient(depth_v)

    sv_pa = np.cumsum(rhob_v * 9.81 * dz)
    
    sv_pa += sv_pa[0]

    st.write("dz stats:", float(np.nanmin(dz)), float(np.nanmax(dz)), float(np.nanmean(dz)))
    st.write("Valid dz count:", int(np.sum(np.isfinite(dz))))
    st.write("Valid rhob count:", int(np.sum(np.isfinite(rhob_v))))

    return sv_pa / 1e6

# ======================================================
# HYDROSTATIC PRESSURE
# ======================================================
def hydrostatic_pressure_fix(depth, depth_unit="m", rho_w=1000, g=9.81, fluid="fresh"):
    if fluid == "seawater":
        rho_w = 1030
    elif fluid == "fresh":
        rho_w = 1000

    depth = np.asarray(depth, dtype=float)

    # ❌ JANGAN convert lagi kalau sudah m
    if depth_unit == "m":
        depth_m = depth
    else:
        depth_m = depth * 0.3048

    return rho_w * g * depth_m / 1e6

def hydrostatic_pressure(depth, depth_unit="m", rho_w=1000, g=9.81, fluid="fresh"):

    depth = np.asarray(depth, dtype=float)

    if depth_unit != "m":
        depth = depth * 0.3048

    rho_w = 1030 if fluid == "seawater" else 1000

    return rho_w * g * depth / 1e6

# ======================================================
# PORE PRESSURE — EATON (RESISTIVITY)
# ======================================================
def calculate_pore_pressure_eaton_resistivity(
    sv,
    depth,
    rt,
    rt_normal,
    exponent=1.2,
    depth_unit="auto",
    fluid="fresh"
):
    # ph = hydrostatic_pressure(depth, depth_unit)
    ph = hydrostatic_pressure(depth, depth_unit, fluid=fluid)

    rt = _to_numpy(rt)
    rt_normal = _to_numpy(rt_normal)

    ratio = np.where((rt > 0) & (rt_normal > 0), rt_normal / rt, np.nan)
    ratio = np.clip(ratio, 0.2, 5.0)

    pp = sv - (sv - ph) * ratio ** exponent
    return np.clip(pp, ph, sv)


# ======================================================
# PORE PRESSURE — EATON (SONIC)
# ======================================================
def calculate_pore_pressure_eaton_sonic(sv, depth, dt, dt_normal, exponent=3.0,
                                        depth_unit="m", fluid="fresh",
                                        ratio_mode="dt/dtn"):

    sv = np.asarray(sv, dtype=float)
    depth = np.asarray(depth, dtype=float)

    # FORCE ALIGNMENT CHECK
    if len(sv) != len(depth):
        raise ValueError(f"sv ({len(sv)}) and depth ({len(depth)}) mismatch")

    ph = hydrostatic_pressure(depth, depth_unit, fluid=fluid)

    dt = _to_numpy(dt)
    dt_normal = _to_numpy(dt_normal)

    if ratio_mode == "dt/dtn":
        ratio = dt / dt_normal
    else:
        ratio = dt_normal / dt
    ratio = np.clip(ratio, 0.9, 1.8)
    pp = sv - (sv - ph) * ratio ** exponent
    return np.clip(pp, ph, sv)


# ======================================================
# PORE PRESSURE — DENSITY (UNDERCOMPACTION)
# ======================================================
def calculate_pore_pressure_density(
    rhob,
    rhob_normal,
    depth,
    sv,
    rhob_unit="kg/m3",
    depth_unit="auto",
    shale_mask=None,
    g=9.81,
    fluid="fresh"
):
    depth_m = depth_to_meter(depth, depth_unit)

    rhob = rhob_to_kgm3(rhob, rhob_unit)
    rhob_normal = rhob_to_kgm3(rhob_normal, rhob_unit)

    # CLEAN
    rhob = np.where(rhob > 0, rhob, np.nan)
    rhob_normal = np.where(rhob_normal > 0, rhob_normal, np.nan)

    # =========================
    # SHALENESS FILTER
    # =========================
    if shale_mask is None:
        shale_mask = rhob < 2400  # fallback simple shale proxy

    # =========================
    # SORTING SAFE
    # =========================
    idx = np.argsort(depth_m)

    depth_s = depth_m[idx]
    rhob_s = rhob[idx]
    rhobn_s = rhob_normal[idx]
    sv_s = sv[idx]
    shale_s = shale_mask[idx]

    dz = np.gradient(depth_s)
    dz[dz <= 0] = np.nan

    delta_rho = np.where(shale_s, rhob_s - rhobn_s, np.nan)

    # smoothing (IMPORTANT)
    # delta_rho = pd.Series(delta_rho).rolling(5, min_periods=1).mean().values
    delta_rho = pd.Series(delta_rho).rolling(15, min_periods=1).mean().values
    delta_sigma = np.nancumsum(delta_rho * g * dz) / 1e6

    pp_s = sv_s - delta_sigma

    # =========================
    # RESTORE ORIGINAL ORDER
    # =========================
    pp = np.full_like(pp_s, np.nan)
    pp[idx] = pp_s

    # ph = hydrostatic_pressure(depth, depth_unit)
    ph = hydrostatic_pressure(depth, depth_unit, fluid=fluid)

    return np.clip(pp, ph, sv)

# ======================================================
# PORE PRESSURE — BOWERS (VELOCITY)
# ======================================================
def calculate_pore_pressure_bowers(vp, sv, vp_unit="m/s", A=4.5, B=0.6, V0=1500):
    vp = _to_numpy(vp)
    if vp_unit == "ft/s":
        vp = vp * 0.3048
    elif vp_unit == "dt_us_per_ft":
        vp = 0.3048e6 / vp
    vp = np.where(vp > V0, vp, np.nan)
    sigma_eff = ((vp - V0) / A) ** (1 / B)
    sigma_eff = np.maximum(sigma_eff, 0)
    sigma_eff = np.clip(sigma_eff, 0, sv)
    pp = sv - sigma_eff
    return np.clip(pp, 0, sv)

# ======================================================
# ELASTIC PROPERTIES (DYNAMIC)
# ======================================================
def calculate_dynamic_elastic(
    dt_us_per_ft,
    rhob,
    vs_input=None,
    vs_unit="m/s",
    vp_vs_ratio=1.73,
    rhob_unit="kg/m3",
    guardrail=True
):
    """
    Calculate dynamic elastic properties from sonic & density.

    Returns dict:
    - young_dyn_gpa
    - poisson
    - vp_m_s
    - vs_m_s
    - qc_flag
    """

    dt = _to_numpy(dt_us_per_ft).astype(float)
    rhob = _to_numpy(rhob).astype(float)

    # ======================
    # UNIT HANDLING
    # ======================
    if rhob_unit.lower() in ["g/cc", "gcc"]:
        rhob_si = rhob * 1000.0      # kg/m3
    elif rhob_unit.lower() in ["kg/m3", "kg/m³"]:
        rhob_si = rhob
    else:
        raise ValueError("Unknown RHOB unit")

    # ======================
    # QC FLAG (NO CLAMP)
    # ======================
    qc_flag = np.zeros_like(dt, dtype=bool)

    if guardrail:
        qc_flag |= (dt < 40) | (dt > 250)
        qc_flag |= (rhob_si < 1800) | (rhob_si > 3000)

    # ======================
    # SONIC → VELOCITY
    # ======================
    vp = 0.3048e6 / dt

    if vs_input is not None:
        vs_input = np.asarray(vs_input, dtype=float)

        if vs_unit == "m/s":
            vs = vs_input
        elif vs_unit == "ft/s":
            vs = vs_input * 0.3048
        elif vs_unit == "µs/ft":
            vs = 0.3048e6 / vs_input
        else:
            raise ValueError("Unknown Vs unit")

    else:
        # fallback kalau tidak ada Vs log
        vs = vp / vp_vs_ratio

    # ======================
    # QC VELOCITY (IMPORTANT)
    # ======================
    if guardrail:
        qc_flag |= (vs < 500) | (vs > 4500)
        qc_flag |= (vp <= vs)   # 🔥 physics violation (very important)

    # ======================
    # DYNAMIC ELASTIC (PURE PHYSICS)
    # ======================
    young_pa = (
        rhob_si * vs**2 *
        (3 * vp**2 - 4 * vs**2) /
        (vp**2 - vs**2)
    )

    poisson = (vp**2 - 2 * vs**2) / (2 * (vp**2 - vs**2))
    if guardrail:
        poisson = np.clip(poisson, 0.05, 0.45)

    young_gpa = young_pa / 1e9

    if guardrail:
        qc_flag |= (young_gpa < 1) | (young_gpa > 150)

    return {
        "young_dyn_gpa": young_gpa,
        "poisson": poisson,
        "vp_m_s": vp,
        "vs_m_s": vs,
        "qc_flag": qc_flag
    }


# ======================================================
# ELASTIC PROPERTIES (STATIC)
# ======================================================
def dynamic_to_static_young(young_dynamic, method="linear", guardrail=True):
    yd = _to_numpy(young_dynamic).astype(float)

    if method == "linear":
        ys = 0.6 * yd
    elif method == "soft_rock":
        ys = 0.5 * yd
    elif method == "stiff_rock":
        ys = 0.7 * yd
    else:
        raise ValueError("Unknown static conversion")

    qc_flag = np.zeros_like(ys, dtype=bool)
    if guardrail:
        qc_flag |= (ys < 0.5) | (ys > 120)

    return ys, qc_flag


# ======================================================
# UCS ESTIMATION
# ======================================================
def ucs_horsrud(young_static, guardrail=True):
    ys = _to_numpy(young_static)

    ucs = 2.5 * (ys ** 1.1)

    # QC flag: True = VALID
    qc = np.isfinite(ucs)

    if guardrail:
        valid = (
            (ys > 1.0) & (ys < 120.0) &
            (ucs >= 1.0) & (ucs <= 300.0)
        )
        qc &= valid
        ucs = np.where(qc, ucs, np.nan)

    return ucs, qc


def ucs_mcnally(dt_us_per_ft, guardrail=True):
    dt = _to_numpy(dt_us_per_ft)

    ucs = 1200.0 * (dt ** -1.25)

    qc = np.isfinite(ucs)

    if guardrail:
        valid = (
            (dt >= 60.0) & (dt <= 250.0) &
            (ucs >= 1.0) & (ucs <= 300.0)
        )
        qc &= valid
        ucs = np.where(qc, ucs, np.nan)

    return ucs, qc


def ucs_bradford(dt_us_per_ft, guardrail=True):
    dt = _to_numpy(dt_us_per_ft)

    vp = 0.3048e6 / dt  # m/s
    ucs = 0.035 * vp - 31.5

    qc = np.isfinite(ucs)

    if guardrail:
        valid = (
            (dt >= 60.0) & (dt <= 250.0) &
            (ucs >= 1.0) & (ucs <= 300.0)
        )
        qc &= valid
        ucs = np.where(qc, ucs, np.nan)

    return ucs, qc



# ======================================================
# HORIZONTAL STRESS (UNIAXIAL STRAIN)
# ======================================================
def horizontal_stress(sv, pp, nu):
    return nu / (1 - nu) * (sv - pp) + pp


# ======================================================
# WELLBORE LIMITS
# ======================================================
# def breakout_pressure(UCS, Shmin, pp, k=0.75):
    # """
    # Conservative collapse proxy
    # """
    # return pp + k * (Shmin - pp) + 0.2 * UCS
# def tensile_pressure(pp, sv):
    # return np.maximum(1.1 * pp, sv * 1.05)

# def breakout_pressure(UCS, Shmin, Shmax, pp):
    # """
    # Wellbore collapse pressure (MPa)
    # Kirsch + Mohr-Coulomb
    # """
    # return (3*Shmin - Shmax - UCS) + pp

def breakout_pressure(UCS, Shmin, Shmax, pp):
    """
    Simplified Mohr-Coulomb collapse proxy
    """
    pc_empirical = pp + 0.75*(Shmin - pp) + 0.2*UCS
    pc_physics   = 3*Shmin - Shmax - UCS + pp

    pc = np.maximum(pc_physics, pc_empirical)
    return pc

# def breakout_pressure(UCS, Shmin, Shmax, Pp):
    # pc = 3*Shmin - Shmax - UCS + Pp
    
    # # 🔥 critical fix
    # pc = np.maximum(pc, Pp + 0.5)  # safety margin
    
    # return pc

# def tensile_pressure(pp, sv, k=0.9):
    # """
    # Estimate fracture/tensile pressure in MPa
    # pp: pore pressure (MPa)
    # sv: overburden (MPa)
    # k: fracture factor (default 0.9 for conservative)
    # """
    # return pp + k * (sv - pp)

def tensile_pressure(pp, shmin, shmax, T0=0):
    """
    Kirsch-based fracture pressure (MPa)
    """
    pf = 3 * shmin - shmax - pp + T0
    pf = np.maximum(pf, pp + 1.0)  # minimal margin
    return np.maximum(pf, pp + 0.5)

# ======================================================
# NCT METHODS
# ======================================================
def rhob_nct_linear(depth, depth_unit="auto", rho0=1900, grad=0.45):
    depth_m = depth_to_meter(depth, depth_unit)
    return rho0 + grad * depth_m

def rhob_nct_exponential(depth, depth_unit="auto", rho0=1900, rho_matrix=2650, k=5e-4):
    depth_m = depth_to_meter(depth, depth_unit)
    return rho_matrix - (rho_matrix - rho0) * np.exp(-k * depth_m)

def rhob_nct_envelope(rhob, window=200):
    rhob = np.where(rhob > 0, rhob, np.nan)
    return pd.Series(rhob).rolling(window, min_periods=30).quantile(0.15).values

def calculate_dt_normal(depth, depth_unit="auto", dt0=120.0, dt_matrix=55.0, k=5e-4):
    depth_m = depth_to_meter(depth, depth_unit)
    return dt_matrix - (dt_matrix - dt0) * np.exp(-k * depth_m)
    

# ======================================================
# FAULTING REGIME (ANDERSON)
# ======================================================
def faulting_regime(sv, shmin, shmax):
    if sv >= shmax >= shmin:
        return "Normal Faulting"
    if shmax >= sv >= shmin:
        return "Strike-Slip"
    if shmax >= shmin >= sv:
        return "Reverse Faulting"
    return "Undefined"


def render_stress_polygon(df):
    st.subheader("Stress Polygons (Zoback-o-gram)")

    required_cols = {"Sv_MPa", "PorePressure_MPa", "UCS_MPa"}
    if df is None or not required_cols.issubset(df.columns):
        st.warning("Data geomekanika belum tersedia. Hitung Stress & Pore Pressure terlebih dahulu.")
        return

    # Pilih unit
    unit = st.selectbox("Select Unit", ["MPa", "psi"])
    conv = 1.0 if unit == "MPa" else 145.038  # MPa -> psi

    # Pilih depth index
    idx = st.slider("Select Depth Index", 0, len(df)-1, len(df)-1)

    Sv = df.loc[idx, "Sv_MPa"] * conv
    Pp = df.loc[idx, "PorePressure_MPa"] * conv
    UCS = df.loc[idx, "UCS_MPa"] * conv

    # Pilih Mud Pressure dan Breakout Width
    Pm = st.number_input(f"Mud Pressure ({unit})", value=float(Sv*0.5))
    Wbo = st.number_input("Wellbore breakout width (degree)", value=0.0, min_value=0.0, max_value=180.0)

    # Lower limit of Shmin
    Sh = 0.6 * Sv

    # Upper limit of SHmax (simple envelope)
    SH = 3.1 * (Sv - Pp) + Pp

    # Axis
    Sv_x = np.arange(0, SH + 10000, 10)

    # Sv line
    ax.plot(Sv_x, Sv_x, color='green', label='Sv line')
    ax.plot(Sv, Sv, 'o', color='black', label='Sv data')

    # Normal Faulting (NF)
    nf_x = np.array([Sh, Sh, Sv, Sh])
    nf_y = np.array([Sh, Sv, Sv, Sh])
    ax.fill(nf_x, nf_y, color='blue', alpha=0.3, label='Normal Faulting (NF)')

    # Strike Slip (SS)
    ss_x = np.array([Sh, Sv, Sv, Sh])
    ss_y = np.array([Sv, Sv, SH, Sv])
    ax.fill(ss_x, ss_y, color='red', alpha=0.3, label='Strike Slip (SS)')

    # Reverse Faulting (RF)
    rf_x = np.array([Sv, Sv, SH, Sv])
    rf_y = np.array([Sv, SH, SH, Sv])
    ax.fill(rf_x, rf_y, color='black', alpha=0.3, label='Reverse Faulting (RF)')

    # Tensile fracture line
    SH_tensile = (3*Sh) - ((2*Pp) + (Pm - Pp))
    ax.plot(Sv_x, SH_tensile, '--', color='blue', label='Tensile fracture line')

    # Wellbore breakout line
    SH_breakout = (UCS + 2*Pp + (Pm - Pp) - (Sv_x * (1 + 2*np.cos(np.deg2rad(180-Wbo))))) / (1 - 2*np.cos(np.deg2rad(180-Wbo)))
    ax.plot(Sv_x, SH_breakout, '--', color='orange', label='Wellbore breakout line')

    ax.set_xlabel(f'Shmin ({unit})')
    ax.set_ylabel(f'SHmax ({unit})')
    ax.set_title(f'Stress Polygon at Depth Index {idx}')
    ax.set_xlim(0, SH + 10000)
    ax.set_ylim(0, SH + 10000)
    ax.set_aspect('equal')
    ax.grid(True)
    ax.legend()
    st.pyplot(fig)
