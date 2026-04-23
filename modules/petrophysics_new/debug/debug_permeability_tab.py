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
        f"PERMEABILITY_QC_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 QC LOG SAVED: {file_path}")
    return file_path


# =========================================================
# MAIN DEBUG FUNCTION
# =========================================================
def debug_permeability_tab(
    depth_m,
    perm,
    phi=None,
    sw=None,
    t2=None,
    name="PERMEABILITY_QC"
):

    log("\n" + "=" * 60)
    log(f"🚨 {name} DEBUG REPORT")
    log("=" * 60)

    depth_m = np.asarray(depth_m)
    perm = np.asarray(perm)

    # =========================================================
    # 1. BASIC SHAPE CHECK
    # =========================================================
    log("\n🧪 BASIC CHECK")

    log("Depth shape:", depth_m.shape)
    log("Perm shape:", perm.shape)

    assert len(depth_m) == len(perm), "Shape mismatch detected!"

    # =========================================================
    # 2. NAN / INF CHECK
    # =========================================================
    log("\n🧪 NAN / INF CHECK")

    log("NaN Perm:", np.isnan(perm).sum())
    log("Inf Perm:", np.isinf(perm).sum())

    assert np.isfinite(perm).any(), "All permeability invalid!"

    # =========================================================
    # 3. PERMEABILITY RANGE CHECK (PHYSICAL)
    # =========================================================
    log("\n🧪 PHYSICAL RANGE CHECK")

    perm_clean = np.asarray(perm, dtype=float)

    valid = np.isfinite(perm_clean)

    if np.sum(valid) > 0:

        pmin = np.nanmin(perm_clean)
        pmax = np.nanmax(perm_clean)

        log("Perm min/max:", pmin, pmax)

        # permeability should NOT be negative
        neg = np.where((perm_clean < 0) & valid)[0]
        log("Negative perm values:", len(neg))

        assert np.all(perm_clean[valid] >= 0), "Negative permeability detected"

        # extreme high check (log scale sanity)
        high = np.where(perm_clean > 10000)[0]
        log("Extreme perm (>10000 mD):", len(high))

    else:
        log("⚠️ No valid permeability data")

    # =========================================================
    # 4. LOG DISTRIBUTION CHECK (IMPORTANT)
    # =========================================================
    log("\n🧪 LOG DISTRIBUTION CHECK")

    if np.sum(valid) > 0:

        perm_log = np.log10(np.where(perm_clean > 0, perm_clean, np.nan))

        log("log10 perm min/max:",
            np.nanmin(perm_log),
            np.nanmax(perm_log))

        # sanity range for reservoir rocks
        if np.nanmax(perm_log) > 4:
            log("⚠️ Very high permeability detected (>10,000 mD)")

        if np.nanmin(perm_log) < -6:
            log("⚠️ Extremely tight rock detected (<1e-6 mD)")

    # =========================================================
    # 5. PHI vs PERM RELATIONSHIP CHECK
    # =========================================================
    if phi is not None:

        phi = np.asarray(phi)

        log("\n🧪 PHI-PERM CONSISTENCY CHECK")

        assert len(phi) == len(perm), "PHI-PERM mismatch"

        valid_mask = np.isfinite(phi) & np.isfinite(perm_clean)

        if np.sum(valid_mask) > 10:

            corr = np.corrcoef(phi[valid_mask], perm_clean[valid_mask])[0, 1]

            log("Phi-Perm correlation:", corr)

            if corr < 0:
                log("⚠️ Negative correlation (unusual in reservoirs)")

            if corr < 0.1:
                log("⚠️ Weak phi-perm relationship")

        else:
            log("⚠️ Not enough valid data for correlation")

    # =========================================================
    # 6. SW EFFECT (OPTIONAL)
    # =========================================================
    if sw is not None:

        sw = np.asarray(sw)

        log("\n🧪 SW-PERM CHECK")

        valid_mask = np.isfinite(sw) & np.isfinite(perm_clean)

        if np.sum(valid_mask) > 10:

            corr = np.corrcoef(sw[valid_mask], perm_clean[valid_mask])[0, 1]

            log("Sw-Perm correlation:", corr)

            if corr > 0:
                log("⚠️ Positive Sw-Perm correlation (unusual)")

        else:
            log("⚠️ Not enough SW data")

    # =========================================================
    # 7. T2 CHECK (NMR)
    # =========================================================
    if t2 is not None:

        t2 = np.asarray(t2)

        log("\n🧪 T2-PERM CHECK")

        valid_mask = np.isfinite(t2) & np.isfinite(perm_clean)

        if np.sum(valid_mask) > 10:

            corr = np.corrcoef(t2[valid_mask], perm_clean[valid_mask])[0, 1]

            log("T2-Perm correlation:", corr)

        else:
            log("⚠️ Not enough T2 data")

    # =========================================================
    # 8. DEPTH ALIGNMENT CHECK
    # =========================================================
    log("\n🧪 DEPTH CHECK")

    depth_diff = np.diff(depth_m)

    log("Depth range:", depth_m.min(), depth_m.max())
    log("dz median:", np.median(depth_diff))

    assert np.all(depth_diff > 0), "Depth not monotonic"

    # =========================================================
    # 9. ALIGNMENT SNAPSHOT
    # =========================================================
    log("\n🧪 SNAPSHOT")

    log("Perm first 5:", perm[:5])
    log("Perm last 5:", perm[-5:])

    # =========================================================
    # 10. SUMMARY
    # =========================================================
    log("\n✅ QC COMPLETED")
    log("=" * 60)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Petrophysics\perm tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "perm_min": np.nanmin(perm),
        "perm_max": np.nanmax(perm),
        "depth_range": (depth_m.min(), depth_m.max())
    }