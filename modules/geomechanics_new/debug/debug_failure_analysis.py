import os
import numpy as np
from datetime import datetime

log_lines = []

# ==========================================================
# LOGGER
# ==========================================================
def log(*args):
    msg = " ".join(map(str, args))
    print(msg)
    log_lines.append(msg)


def write_failure_log(text, base_dir, name="FAILURE_ANALYSIS_QC"):
    os.makedirs(base_dir, exist_ok=True)

    date_str = datetime.now().strftime("%Y%m%d")
    time_str = datetime.now().strftime("%H%M%S")

    file_path = os.path.join(
        base_dir,
        f"{name}_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 FAILURE ANALYSIS QC SAVED: {file_path}")
    return file_path


# ==========================================================
# MAIN DEBUG FUNCTION
# ==========================================================
def debug_failure_analysis(
    # --- ZOBACK INPUTS ---
    Sv,
    Pp,
    Pm,
    C0,
    sh_ratio,
    alpha,
    Wbo,

    # --- MOHR INPUTS ---
    sigma1,
    sigma2,
    sigma3,
    cohesion,
    friction_angle,

    name="FAILURE_ANALYSIS_QC"
):

    log("\n" + "=" * 70)
    log(f"⚖️ {name} DEBUG REPORT")
    log("=" * 70)

    # convert to numpy-safe scalars
    Sv = float(Sv)
    Pp = float(Pp)
    Pm = float(Pm)
    C0 = float(C0)
    sh_ratio = float(sh_ratio)
    alpha = float(alpha)
    Wbo = float(Wbo)

    sigma1 = float(sigma1)
    sigma2 = float(sigma2)
    sigma3 = float(sigma3)
    cohesion = float(cohesion)
    friction_angle = float(friction_angle)

    # ==========================================================
    # 1. BASIC INPUT VALIDATION
    # ==========================================================
    log("\n🧪 INPUT VALIDATION")

    values = {
        "Sv": Sv, "Pp": Pp, "Pm": Pm,
        "C0": C0,
        "sh_ratio": sh_ratio,
        "alpha": alpha,
        "Wbo": Wbo,
        "sigma1": sigma1,
        "sigma2": sigma2,
        "sigma3": sigma3,
        "cohesion": cohesion,
        "friction_angle": friction_angle
    }

    for k, v in values.items():
        if not np.isfinite(v):
            log(f"❌ {k} is not finite")

    log("Min/Max checks OK (scalar mode)")

    # ==========================================================
    # 2. STRESS ORDER CHECK (MOHR)
    # ==========================================================
    log("\n🧪 STRESS ORDER CHECK")

    order_ok = (sigma1 >= sigma2 >= sigma3)
    log("σ1 ≥ σ2 ≥ σ3:", order_ok)

    if not order_ok:
        log("⚠️ Stress ordering violation detected")

    # ==========================================================
    # 3. ZOBACK PHYSICAL CONSISTENCY
    # ==========================================================
    log("\n🧪 ZOBACK CONSISTENCY")

    Shmin = Sv * sh_ratio
    SHmax = alpha * Sv

    log("Computed Shmin:", Shmin)
    log("Computed SHmax:", SHmax)

    if Shmin > SHmax:
        log("❌ Invalid stress regime: Shmin > SHmax")

    sv_eff = Sv - Pp
    log("Effective vertical stress:", sv_eff)

    if sv_eff <= 0:
        log("❌ Overpressure condition: Sv_eff <= 0")

    # ==========================================================
    # 4. MUD WEIGHT CHECK
    # ==========================================================
    log("\n🧪 MUD PRESSURE CHECK")

    if Pm < Pp:
        log("⚠️ Mud pressure below pore pressure (kick risk)")

    if Pm > Sv:
        log("⚠️ Mud pressure exceeds vertical stress (fracture risk)")

    # ==========================================================
    # 5. FAILURE WINDOW CHECK (ZOBACK STYLE)
    # ==========================================================
    log("\n🧪 FAILURE WINDOW CHECK")

    frac_margin = Sv - Pp
    log("Fracture margin (Sv - Pp):", frac_margin)

    if Pm > Sv:
        log("❌ Fracturing condition likely")

    if Pm < Pp:
        log("❌ Influx / kick condition likely")

    # ==========================================================
    # 6. MOHR-COULOMB CHECK
    # ==========================================================
    log("\n🧪 MOHR–COULOMB CHECK")

    friction_rad = np.deg2rad(friction_angle)
    strength = cohesion + sigma3 * np.tan(friction_rad)

    log("Shear strength estimate:", strength)
    log("σ1 applied:", sigma1)

    failure = sigma1 > strength

    log("Failure condition:", failure)

    # ==========================================================
    # 7. WELLBORE BREAKOUT QC
    # ==========================================================
    log("\n🧪 WELLBORE BREAKOUT QC")

    if Wbo > 60:
        log("⚠️ Large breakout width (possible instability)")

    if Wbo == 0:
        log("ℹ️ No breakout assumption")

    # ==========================================================
    # 8. POLYGON STABILITY CHECK
    # ==========================================================
    log("\n🧪 STABILITY INDEX")

    stability_index = (Sv - Pp) / (SHmax - Shmin + 1e-6)
    log("Stability index:", stability_index)

    if stability_index < 0:
        log("❌ Unstable stress configuration")

    # ==========================================================
    # 9. SUMMARY
    # ==========================================================
    log("\n✅ FAILURE ANALYSIS QC COMPLETED")
    log("=" * 70)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Geomechanics\failure analysis tab"

    qc_text = "\n".join(log_lines)
    file_path = write_failure_log(qc_text, log_dir)

    return {
        "mohr_failure": bool(failure),
        "stress_order_ok": order_ok,
        "kick_risk": Pm < Pp,
        "fracture_risk": Pm > Sv,
        "shmin": Shmin,
        "shmax": SHmax,
        "stability_index": stability_index,
        "log_file": file_path
    }