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
        f"POROSITY_QC_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 QC LOG SAVED: {file_path}")
    return file_path


def debug_porosity_tab(
    depth,          # ✅ rename: generic (LAS / original depth)
    phi,
    rhob=None,
    dt=None,
    nphi=None,
    vsh=None,
    dz_expected=None,
    name="POROSITY_QC"
):
    log("\n" + "=" * 60)
    log(f"🚨 {name} DEBUG REPORT")
    log("=" * 60)

    # =========================
    # 1. SAFE CONVERSION (LAS READY)
    # =========================
    depth = np.asarray(depth, dtype=float).reshape(-1)
    phi = np.asarray(phi)

    # 🚨 FORCE phi to be 1D array, not scalar
    if np.ndim(phi) == 0:
        raise ValueError(
            f"PHI is scalar (shape=0). Expected array with depth length={len(depth)}"
        )

    phi = np.asarray(phi, dtype=float).reshape(-1)

    # =========================
    # 2. BASIC CHECK
    # =========================
    log("\n🧪 BASIC CHECK")
    log("Depth shape:", depth.shape)
    log("PHI shape:", phi.shape)

    if depth.size != phi.size:
        raise ValueError(
            f"Shape mismatch: depth={depth.size}, phi={phi.size}. "
            "Check LAS depth alignment or resampling."
        )

    # =========================
    # 3. DEPTH QC (LAS TRUE DEPTH)
    # =========================
    log("\n🧪 DEPTH QC (LAS ORIGINAL)")

    depth_diff = np.diff(depth)

    log("Depth min/max:", depth.min(), depth.max())
    log("dz stats:", depth_diff.min(), np.median(depth_diff), depth_diff.max())

    if not np.all(depth_diff > 0):
        raise ValueError("Depth is not strictly increasing (LAS issue or sorting needed)")

    if dz_expected is not None:
        log("Expected dz:", dz_expected)
        if not np.allclose(np.median(depth_diff), dz_expected, atol=1e-3):
            log("⚠ WARNING: dz mismatch (LAS sampling difference detected)")

    # =========================
    # 4. NAN CHECK
    # =========================
    log("\n🧪 NAN / INF CHECK")

    log("NaN PHI:", np.isnan(phi).sum())
    log("Inf PHI:", np.isinf(phi).sum())

    bad_mask = ~np.isfinite(phi)

    if bad_mask.any():
        log("Bad PHI count:", bad_mask.sum())
        log("Example bad values:", phi[bad_mask][:10])

    # =========================
    # 5. PHYSICS CHECK
    # =========================
    log("\n🧪 PHI PHYSICAL CHECK")

    log("PHI min/max:", np.nanmin(phi), np.nanmax(phi))

    neg = phi < 0
    high = phi > 1

    log("Negative PHI:", np.sum(neg))
    log("PHI > 1:", np.sum(high))

    # optional: do NOT crash, only clean warning style
    phi_clean = np.where((phi < 0) | (phi > 1), np.nan, phi)

    # =========================
    # 6. GRADIENT QC (LAS DEPTH BASED)
    # =========================
    phi_grad = np.gradient(phi_clean, depth)
    log("PHI gradient mean:", np.nanmean(phi_grad))

    # =========================
    # 7. OPTIONAL LOGS
    # =========================
    if rhob is not None:
        rhob = np.asarray(rhob, dtype=float).flatten()
        log("\n🧪 RHOB CHECK")
        log("RHOB min/max:", np.nanmin(rhob), np.nanmax(rhob))

    if dt is not None:
        dt = np.asarray(dt, dtype=float).flatten()
        log("\n🧪 DT CHECK")
        log("DT min/max:", np.nanmin(dt), np.nanmax(dt))

    if nphi is not None:
        nphi = np.asarray(nphi, dtype=float).flatten()
        log("\n🧪 NPHI CHECK")
        log("NPHI min/max:", np.nanmin(nphi), np.nanmax(nphi))

    if vsh is not None:
        vsh = np.asarray(vsh, dtype=float).flatten()
        log("\n🧪 VSH CHECK")
        log("VSH min/max:", np.nanmin(vsh), np.nanmax(vsh))

    # =========================
    # 8. SUMMARY
    # =========================
    log("\n✅ QC COMPLETED")
    log("=" * 60)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Petrophysics\poro tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "phi_min": float(np.nanmin(phi_clean)),
        "phi_max": float(np.nanmax(phi_clean)),
        "depth_range": (float(depth.min()), float(depth.max()))
    }