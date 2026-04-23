import os
import numpy as np
from datetime import datetime

log_lines = []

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
        f"mud_window_qc_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 QC LOG SAVED: {file_path}")
    return file_path


# ==========================================================
# MAIN DEBUG FUNCTION
# ==========================================================
def debug_mud_window(
    depth_m,
    sv,
    pp,
    ucs,
    collapse,
    fracture,
    mw_collapse=None,
    mw_fracture=None,
    shmin=None,
    shmax=None,
    name="MUD_WINDOW_QC"
):

    log("\n" + "=" * 60)
    log(f"🪟 {name} DEBUG REPORT")
    log("=" * 60)

    depth_m = np.asarray(depth_m, dtype=float)
    sv = np.asarray(sv, dtype=float)
    pp = np.asarray(pp, dtype=float)
    ucs = np.asarray(ucs, dtype=float)
    collapse = np.asarray(collapse, dtype=float)
    fracture = np.asarray(fracture, dtype=float)

    # =========================
    # 1. BASIC SHAPE CHECK
    # =========================
    log("\n🧪 BASIC CHECK")

    log("Depth:", depth_m.shape)
    log("Sv:", sv.shape)
    log("PP:", pp.shape)
    log("UCS:", ucs.shape)

    assert len(depth_m) == len(sv) == len(pp) == len(ucs), "Shape mismatch detected!"

    # =========================
    # 2. NAN / INF CHECK
    # =========================
    log("\n🧪 NAN / INF CHECK")

    log("Sv NaN:", np.isnan(sv).sum())
    log("PP NaN:", np.isnan(pp).sum())
    log("UCS NaN:", np.isnan(ucs).sum())

    assert np.isfinite(sv).any(), "SV invalid"
    assert np.isfinite(pp).any(), "PP invalid"
    assert np.isfinite(ucs).any(), "UCS invalid"

    # =========================
    # 3. DEPTH QC
    # =========================
    log("\n🧪 DEPTH QC")

    d = np.diff(depth_m)

    log("Depth min/max:", depth_m.min(), depth_m.max())
    log("Median dz:", np.nanmedian(d))

    assert np.all(d > 0), "Depth not monotonic"

    # =========================
    # 4. STRESS CHECK
    # =========================
    log("\n🧪 STRESS CHECK")

    log("Sv min/max:", np.nanmin(sv), np.nanmax(sv))
    log("PP min/max:", np.nanmin(pp), np.nanmax(pp))

    sv_pp_viol = np.where(pp > sv)[0]
    log("PP > Sv violations:", len(sv_pp_viol))

    # =========================
    # 5. MUD WINDOW CHECK
    # =========================
    log("\n🧪 MUD WINDOW CHECK")

    window = fracture - collapse
    log("Mud window min/max:", np.nanmin(window), np.nanmax(window))
    log("Mean mud window:", np.nanmean(window))

    narrow = np.where(window < 1.0)[0]
    log("Narrow window (<1 ppg equivalent pressure):", len(narrow))

    if len(narrow) > 0:
        log("Example depths (narrow):", depth_m[narrow[:5]])

    # =========================
    # 6. COLLAPSE CHECK
    # =========================
    log("\n🧪 COLLAPSE CHECK")

    log("Collapse min/max:", np.nanmin(collapse), np.nanmax(collapse))

    collapse_viol = np.where(collapse < pp)[0]
    log("Collapse < PP violations:", len(collapse_viol))

    # =========================
    # 7. FRACTURE CHECK
    # =========================
    log("\n🧪 FRACTURE CHECK")

    log("Fracture min/max:", np.nanmin(fracture), np.nanmax(fracture))

    frac_viol = np.where(fracture < collapse)[0]
    log("Fracture < Collapse violations:", len(frac_viol))

    # =========================
    # 8. MW CHECK (if available)
    # =========================
    if mw_collapse is not None and mw_fracture is not None:

        mw_collapse = np.asarray(mw_collapse, dtype=float)
        mw_fracture = np.asarray(mw_fracture, dtype=float)

        log("\n🧪 MUD WEIGHT CHECK")

        mw_window = mw_fracture - mw_collapse

        log("MW Collapse min/max:", np.nanmin(mw_collapse), np.nanmax(mw_collapse))
        log("MW Fracture min/max:", np.nanmin(mw_fracture), np.nanmax(mw_fracture))
        log("MW Window mean:", np.nanmean(mw_window))

        mw_narrow = np.where(mw_window < 1.0)[0]
        log("Narrow MW window:", len(mw_narrow))

        if len(mw_narrow) > 0:
            log("Example MW depths:", depth_m[mw_narrow[:5]])

    # =========================
    # 9. STRESS CONSISTENCY (if SHmin/SHmax available)
    # =========================
    if shmin is not None and shmax is not None:

        shmin = np.asarray(shmin, dtype=float)
        shmax = np.asarray(shmax, dtype=float)

        log("\n🧪 HORIZONTAL STRESS CHECK")

        log("Shmin min/max:", np.nanmin(shmin), np.nanmax(shmin))
        log("Shmax min/max:", np.nanmin(shmax), np.nanmax(shmax))

        viol = np.where(shmax < shmin)[0]
        log("Shmax < Shmin violations:", len(viol))

    # =========================
    # 10. ALIGNMENT CHECK
    # =========================
    log("\n🧪 ALIGNMENT CHECK")

    log("First 5 Collapse:", collapse[:5])
    log("First 5 Fracture:", fracture[:5])
    log("First 5 PP:", pp[:5])

    log("Last 5 Collapse:", collapse[-5:])
    log("Last 5 Fracture:", fracture[-5:])

    # =========================
    # 11. SUMMARY
    # =========================
    log("\n✅ QC COMPLETED")
    log("=" * 60)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Geomechanics\mud window tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "mud_window_mean": np.nanmean(window),
        "collapse_violations": len(collapse_viol),
        "fracture_violations": len(frac_viol),
        "pp_sv_violations": len(sv_pp_viol)
    }