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


def write_qc_log(text, base_dir):
    os.makedirs(base_dir, exist_ok=True)

    date_str = datetime.now().strftime("%Y%m%d")
    time_str = datetime.now().strftime("%H%M%S")

    file_path = os.path.join(
        base_dir,
        f"stress_polygon_qc_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 STRESS POLYGON QC SAVED: {file_path}")
    return file_path


# ==========================================================
# MAIN DEBUG FUNCTION
# ==========================================================
def debug_stress_polygon(
    depth_m,
    sv,
    pp,
    poisson,
    shmin,
    shmax,
    mu=None,
    R=None,
    regime=None,
    name="STRESS_POLYGON_QC"
):

    log("\n" + "=" * 70)
    log(f"🧭 {name} DEBUG REPORT")
    log("=" * 70)

    # convert to numpy
    depth_m = np.asarray(depth_m, dtype=float)
    sv = np.asarray(sv, dtype=float)
    pp = np.asarray(pp, dtype=float)
    poisson = np.asarray(poisson, dtype=float)
    shmin = np.asarray(shmin, dtype=float)
    shmax = np.asarray(shmax, dtype=float)

    # ==========================================================
    # 1. BASIC SHAPE CHECK
    # ==========================================================
    log("\n🧪 BASIC SHAPE CHECK")

    log("Depth:", depth_m.shape)
    log("Sv:", sv.shape)
    log("PP:", pp.shape)
    log("Poisson:", poisson.shape)

    assert len(depth_m) == len(sv) == len(pp), "❌ Core arrays shape mismatch"

    # ==========================================================
    # 2. NAN / INF CHECK
    # ==========================================================
    log("\n🧪 NAN / INF CHECK")

    log("Sv NaN:", np.isnan(sv).sum())
    log("PP NaN:", np.isnan(pp).sum())
    log("Poisson NaN:", np.isnan(poisson).sum())

    log("Shmin NaN:", np.isnan(shmin).sum())
    log("Shmax NaN:", np.isnan(shmax).sum())

    assert np.isfinite(sv).any(), "Sv invalid"
    assert np.isfinite(pp).any(), "PP invalid"

    # ==========================================================
    # 3. DEPTH QC
    # ==========================================================
    log("\n🧪 DEPTH QC")

    d = np.diff(depth_m)

    log("Depth min/max:", np.nanmin(depth_m), np.nanmax(depth_m))
    log("Median dz:", np.nanmedian(d))

    non_monotonic = np.where(d <= 0)[0]
    log("Depth violations:", len(non_monotonic))

    # ==========================================================
    # 4. STRESS BASIC QC
    # ==========================================================
    log("\n🧪 STRESS QC")

    log("Sv min/max:", np.nanmin(sv), np.nanmax(sv))
    log("PP min/max:", np.nanmin(pp), np.nanmax(pp))

    sv_pp = np.where(pp > sv)[0]
    log("PP > Sv violations:", len(sv_pp))

    # ==========================================================
    # 5. EFFECTIVE STRESS CHECK
    # ==========================================================
    log("\n🧪 EFFECTIVE STRESS")

    sv_eff = sv - pp

    log("Sv_eff min/max:", np.nanmin(sv_eff), np.nanmax(sv_eff))

    neg_eff = np.where(sv_eff <= 0)[0]
    log("Negative Sv_eff:", len(neg_eff))

    if len(neg_eff) > 0:
        log("Example depths (overpressure):", depth_m[neg_eff[:5]])

    # ==========================================================
    # 6. HORIZONTAL STRESS QC
    # ==========================================================
    log("\n🧪 HORIZONTAL STRESS QC")

    log("Shmin min/max:", np.nanmin(shmin), np.nanmax(shmin))
    log("Shmax min/max:", np.nanmin(shmax), np.nanmax(shmax))

    sh_viol = np.where(shmax < shmin)[0]
    log("Shmax < Shmin violations:", len(sh_viol))

    # ==========================================================
    # 7. STRESS ORDER CHECK
    # ==========================================================
    log("\n🧪 STRESS ORDER CHECK (Zoback consistency)")

    order_viol = np.where(~((shmin <= sv) & (sv <= shmax)))[0]
    log("Shmin ≤ Sv ≤ Shmax violations:", len(order_viol))

    if len(order_viol) > 0:
        log("Example depths:", depth_m[order_viol[:5]])

    # ==========================================================
    # 8. FRICTION PARAMETER CHECK
    # ==========================================================
    if mu is not None:
        log("\n🧪 FRICTION CHECK")

        log("Mu:", mu)

        if R is not None:
            log("R factor:", R)

    # ==========================================================
    # 9. POLYGON CONSISTENCY CHECK
    # ==========================================================
    log("\n🧪 POLYGON CONSISTENCY")

    sh_range = np.nanmax(shmax) - np.nanmin(shmin)

    log("Stress span (Shmax-Shmin):", sh_range)

    if sh_range <= 0:
        log("❌ Invalid polygon: collapsed stress range")

    # ==========================================================
    # 10. FAULT REGIME AUDIT
    # ==========================================================
    log("\n🧪 FAULT REGIME CHECK")

    if regime is not None:
        log("Detected regime:", regime)

        if len(order_viol) > 0 and regime != "Unphysical":
            log("⚠️ Regime mismatch with stress ordering!")

    # ==========================================================
    # 11. ALIGNMENT CHECK
    # ==========================================================
    log("\n🧪 ALIGNMENT CHECK")

    log("First 5 Sv:", sv[:5])
    log("First 5 PP:", pp[:5])
    log("First 5 Shmin:", shmin[:5])
    log("First 5 Shmax:", shmax[:5])

    # ==========================================================
    # 12. SUMMARY
    # ==========================================================
    log("\n✅ STRESS POLYGON QC COMPLETED")
    log("=" * 70)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Geomechanics\stress polygon tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "sv_pp_violations": len(sv_pp),
        "stress_order_violations": len(order_viol),
        "sh_order_violations": len(sh_viol),
        "depth_violations": len(non_monotonic),
        "negative_effective_stress": len(neg_eff)
    }