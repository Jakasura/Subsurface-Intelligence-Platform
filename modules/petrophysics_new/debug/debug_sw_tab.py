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
        f"SW_QC_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 QC LOG SAVED: {file_path}")
    return file_path


def debug_sw_tab(
    depth_m,
    sw,
    rt=None,
    phi=None,
    vsh=None,
    rw=None,
    method="SW_QC",
    name="SW_QC"
):
    log("\n" + "=" * 60)
    log(f"🚨 {name} DEBUG REPORT ({method})")
    log("=" * 60)

    depth_m = np.asarray(depth_m)
    sw = np.asarray(sw)

    # =========================
    # 1. BASIC CHECK
    # =========================
    log("\n🧪 BASIC CHECK")
    log("Depth shape:", depth_m.shape)
    log("SW shape:", sw.shape)

    assert len(depth_m) == len(sw), "Shape mismatch depth vs SW"

    # =========================
    # 2. NAN / INF CHECK
    # =========================
    log("\n🧪 NAN / INF CHECK")

    log("NaN SW:", np.isnan(sw).sum())
    log("Inf SW:", np.isinf(sw).sum())

    assert np.isfinite(sw).any(), "SW all invalid"
    assert np.isfinite(sw).sum() > 0, "No valid SW values"

    # =========================
    # 3. PHYSICAL RANGE CHECK
    # =========================
    log("\n🧪 SW PHYSICS CHECK")

    log("SW min/max:", np.nanmin(sw), np.nanmax(sw))

    # SW must be 0–1
    low = np.where(sw < 0)[0]
    high = np.where(sw > 1)[0]

    log("SW < 0 count:", len(low))
    log("SW > 1 count:", len(high))

    assert np.nanmax(sw) <= 1.5, "SW too high (unstable model)"
    assert np.nanmin(sw) >= -0.5, "SW too negative"

    # =========================
    # 4. DEPTH QC
    # =========================
    log("\n🧪 DEPTH QC")

    depth_diff = np.diff(depth_m)

    log("Depth min/max:", depth_m.min(), depth_m.max())
    log("dz median:", np.median(depth_diff))

    assert np.all(depth_diff > 0), "Depth not monotonic"

    # =========================
    # 5. RESISTIVITY CHECK (Rt)
    # =========================
    if rt is not None:
        rt = np.asarray(rt, dtype=float)

        log("\n🧪 RT CHECK")

        log("NaN Rt:", np.isnan(rt).sum())
        log("Inf Rt:", np.isinf(rt).sum())

        log("Rt min/max:", np.nanmin(rt), np.nanmax(rt))

        valid = np.isfinite(rt)

        low = np.where((rt <= 0) & valid)[0]
        log("Invalid Rt (<=0):", len(low))

    # =========================
    # 6. POROSITY CHECK
    # =========================
    if phi is not None:
        phi = np.asarray(phi, dtype=float)

        log("\n🧪 PHI CHECK")

        log("NaN PHI:", np.isnan(phi).sum())
        log("Inf PHI:", np.isinf(phi).sum())

        log("PHI min/max:", np.nanmin(phi), np.nanmax(phi))

        assert np.nanmax(phi) <= 1.0, "Porosity > 1 invalid"

        # Archie sensitivity check
        low_phi = np.where(phi < 0.05)[0]
        log("Very low porosity zones:", len(low_phi))

    # =========================
    # 7. VSH CHECK
    # =========================
    if vsh is not None:
        vsh = np.asarray(vsh, dtype=float)

        log("\n🧪 VSH CHECK")

        log("NaN VSH:", np.isnan(vsh).sum())
        log("Inf VSH:", np.isinf(vsh).sum())

        log("VSH min/max:", np.nanmin(vsh), np.nanmax(vsh))

        # sanity
        high_vsh = np.where(vsh > 1)[0]
        log("VSH > 1:", len(high_vsh))

    # =========================
    # 8. SW vs PHI LOGIC CHECK
    # =========================
    log("\n🧪 SW LOGIC CHECK")

    valid = np.isfinite(sw)

    if phi is not None:
        phi = np.asarray(phi, dtype=float)

        if np.sum(valid) > 0:
            viol = np.where((sw > 0.9) & (phi > 0.3))[0]

            log("High SW + High PHI zones:", len(viol))

            if len(viol) > 0:
                log("Example depth:", depth_m[viol[:5]])
                log("SW:", sw[viol[:5]])
                log("PHI:", phi[viol[:5]])

            corr = np.corrcoef(sw[valid], phi[valid])[0, 1]
            log("SW-PHI correlation:", corr)

    # =========================
    # 9. SUMMARY
    # =========================
    log("\n✅ QC COMPLETED")
    log("=" * 60)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Petrophysics\sw tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "sw_min": float(np.nanmin(sw)),
        "sw_max": float(np.nanmax(sw)),
        "depth_range": (float(depth_m.min()), float(depth_m.max()))
    }