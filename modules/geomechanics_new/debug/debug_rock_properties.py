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
        f"rock_properties_qc_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 QC LOG SAVED: {file_path}")
    return file_path


def debug_rock_properties(
    depth_m,
    rhob,
    dt,
    young=None,
    ucs=None,
    vp=None,
    vs=None,
    lithology=None,
    young_qc=None,
    ucs_qc=None,
    name="ROCK_PROPERTIES_QC"
):

    log("\n" + "=" * 60)
    log(f"🧱 {name} DEBUG REPORT")
    log("=" * 60)

    depth_m = np.asarray(depth_m)
    rhob = np.asarray(rhob, dtype=float)
    dt = np.asarray(dt, dtype=float)

    # =========================
    # 1. SHAPE CHECK
    # =========================
    log("\n🧪 BASIC CHECK")

    log("Depth shape:", depth_m.shape)
    log("RHOB shape:", rhob.shape)
    log("DT shape:", dt.shape)

    assert len(depth_m) == len(rhob) == len(dt), "Shape mismatch detected!"

    # =========================
    # 2. NAN / INF CHECK
    # =========================
    log("\n🧪 NAN / INF CHECK")

    log("RHOB NaN:", np.isnan(rhob).sum())
    log("DT NaN:", np.isnan(dt).sum())

    log("RHOB Inf:", np.isinf(rhob).sum())
    log("DT Inf:", np.isinf(dt).sum())

    assert np.isfinite(rhob).any(), "RHOB all invalid"
    assert np.isfinite(dt).any(), "DT all invalid"

    # =========================
    # 3. DEPTH QC
    # =========================
    log("\n🧪 DEPTH QC")

    depth_diff = np.diff(depth_m)

    log("Depth min/max:", depth_m.min(), depth_m.max())
    log("dz median:", np.median(depth_diff))

    assert np.all(depth_diff > 0), "Depth not monotonic"

    # =========================
    # 4. RHOB PHYSICS CHECK
    # =========================
    log("\n🧪 RHOB CHECK")

    log("RHOB min/max:", np.nanmin(rhob), np.nanmax(rhob))

    rhob_viol = np.where((rhob < 1800) | (rhob > 3200))[0]
    log("RHOB physical violations:", len(rhob_viol))

    # =========================
    # 5. DT CHECK
    # =========================
    log("\n🧪 DT CHECK")

    log("DT min/max:", np.nanmin(dt), np.nanmax(dt))

    dt_viol = np.where((dt < 40) | (dt > 300))[0]
    log("DT physical violations:", len(dt_viol))

    # =========================
    # 6. ELASTIC CHECK (if available)
    # =========================
    if young is not None:
        young = np.asarray(young, dtype=float)

        log("\n🧪 YOUNG CHECK")

        log("Young min/max:", np.nanmin(young), np.nanmax(young))

        if young_qc is not None:
            log("Young QC flagged:", np.sum(young_qc))

            if np.sum(young_qc) > 0:
                log("Example QC depths:", depth_m[np.where(young_qc)[:5]])

    # =========================
    # 7. UCS CHECK
    # =========================
    if ucs is not None:
        ucs = np.asarray(ucs, dtype=float)

        log("\n🧪 UCS CHECK")

        log("UCS min/max:", np.nanmin(ucs), np.nanmax(ucs))

        ucs_viol = np.where(ucs < 0)[0]
        log("Negative UCS:", len(ucs_viol))

        if ucs_qc is not None:
            log("UCS QC flagged:", np.sum(ucs_qc))

    # =========================
    # 8. Vp / Vs CHECK
    # =========================
    if vp is not None:
        vp = np.asarray(vp, dtype=float)
        log("\n🧪 Vp CHECK")
        log("Vp min/max:", np.nanmin(vp), np.nanmax(vp))

    if vs is not None:
        vs = np.asarray(vs, dtype=float)
        log("\n🧪 Vs CHECK")
        log("Vs min/max:", np.nanmin(vs), np.nanmax(vs))

    # =========================
    # 9. PHYSICS CONSISTENCY
    # =========================
    if vp is not None and vs is not None:
        log("\n🧪 VP/VS CONSISTENCY")

        viol = np.where(vs >= vp)[0]
        log("Vs >= Vp violations:", len(viol))

        if len(viol) > 0:
            log("Example depths:", depth_m[viol[:5]])

    # =========================
    # 10. LITHOLOGY CHECK
    # =========================
    if lithology is not None:
        lithology = np.asarray(lithology)

        log("\n🧪 LITHOLOGY CHECK")

        unique = np.unique(lithology)
        log("Classes:", unique)

        unknown = np.sum(lithology == "Unknown")
        log("Unknown count:", unknown)

    # =========================
    # 11. SUMMARY
    # =========================
    log("\n✅ QC COMPLETED")
    log("=" * 60)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Geomechanics\rock properties tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "depth_range": (depth_m.min(), depth_m.max()),
        "rhob_violations": len(rhob_viol),
        "dt_violations": len(dt_viol),
    }