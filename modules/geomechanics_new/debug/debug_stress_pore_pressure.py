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
        f"stress_pore_pressure_qc_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 QC LOG SAVED: {file_path}")
    return file_path

def debug_stress_n_pore_pressure(
    depth_m,
    sv,
    ph,
    pp=None,
    rhob=None,
    dz_expected=None,
    name="GEOMECH_QC"
):
    log("\n" + "="*60)
    log(f"🚨 {name} DEBUG REPORT")
    log("="*60)

    depth_m = np.asarray(depth_m)
    sv = np.asarray(sv)
    ph = np.asarray(ph)

    # =========================
    # 1. BASIC SHAPE CHECK
    # =========================
    log("\n🧪 BASIC CHECK")
    log("Depth shape:", depth_m.shape)
    log("SV shape:", sv.shape)
    log("PH shape:", ph.shape)

    assert len(depth_m) == len(sv) == len(ph), "Shape mismatch detected!"

    # =========================
    # 2. NAN / INF CHECK
    # =========================
    log("\n🧪 NAN / INF CHECK")

    log("NaN SV:", np.isnan(sv).sum())
    log("NaN PH:", np.isnan(ph).sum())

    log("Inf SV:", np.isinf(sv).sum())
    log("Inf PH:", np.isinf(ph).sum())

    assert np.isfinite(sv).all(), "SV contains NaN/Inf"
    assert np.isfinite(ph).all(), "PH contains NaN/Inf"

    # =========================
    # 3. DEPTH QC
    # =========================
    log("\n🧪 DEPTH QC")

    depth_diff = np.diff(depth_m)

    log("Depth min/max:", depth_m.min(), depth_m.max())
    log("dz stats:", depth_diff.min(), np.median(depth_diff), depth_diff.max())

    assert np.all(depth_diff > 0), "Depth not monotonic"
    if dz_expected is not None:
        log("Expected dz:", dz_expected)
        assert np.allclose(np.median(depth_diff), dz_expected, atol=1e-3), "dz mismatch"

    # =========================
    # 4. SV PHYSICAL CHECK
    # =========================
    log("\n🧪 SV CHECK")

    log("SV min/max:", sv.min(), sv.max())

    assert np.all(sv >= 0), "SV contains negative values"

    sv_grad = np.gradient(sv, depth_m)
    log("SV gradient mean:", np.mean(sv_grad))

    assert np.mean(sv_grad) > 0.01, "SV gradient too low"
    assert np.mean(sv_grad) < 0.04, "SV gradient too high"

    # =========================
    # 5. PH CHECK
    # =========================
    log("\n🧪 PH CHECK")

    log("PH min/max:", ph.min(), ph.max())

    assert np.all(ph >= 0), "PH contains negative values"

    # =========================
    # 6. PH vs SV PHYSICS CHECK
    # =========================
    log("\n🧪 PHYSICS CONSISTENCY")

    viol_ph_sv = np.where(ph >= sv)[0]

    log("PH > SV violations:", len(viol_ph_sv))

    if len(viol_ph_sv) > 0:
        log("Example violations (first 5):")
        log("Depth:", depth_m[viol_ph_sv[:5]])
        log("PH:", ph[viol_ph_sv[:5]])
        log("SV:", sv[viol_ph_sv[:5]])

    # allow shallow noise tolerance
    assert np.mean(ph < sv) > 0.9, "Too many PH > SV violations"

    # =========================
    # 7. PP CHECK (optional)
    # =========================
    # 7. PP CHECK (optional)
    # =========================
    if pp is not None:
        pp = np.asarray(pp)

        log("\n🧪 PP DEBUG CORE")

        # basic stats BEFORE cleaning
        nan_count = np.isnan(pp).sum()
        inf_count = np.isinf(pp).sum()

        log("PP NaN count:", nan_count)
        log("PP Inf count:", inf_count)

        bad_idx = np.where(~np.isfinite(pp))[0]
        log("Bad PP count:", len(bad_idx))

        if len(bad_idx) > 0:
            log("Example bad depth:", depth_m[bad_idx[:10]])
            log("SV at bad:", sv[bad_idx[:10]])
            log("PH at bad:", ph[bad_idx[:10]])

        # =========================
        # CLEAN PP (IMPORTANT FIX)
        # =========================
        pp_clean = np.array(pp, dtype=float)
        mask = np.isfinite(pp_clean)

        # replace invalid values instead of crashing
        pp_clean[~mask] = np.nan

        log("\n🧪 PP CHECK")

        # shape check
        assert len(pp_clean) == len(depth_m), "PP shape mismatch"

        # SAFE stats (avoid NaN crash)
        if np.all(~np.isfinite(pp_clean)):
            log("⚠️ PP all invalid → skipping QC")
        else:
            log("PP min/max:", np.nanmin(pp_clean), np.nanmax(pp_clean))

            # physics check (SAFE)
            valid_mask = np.isfinite(pp_clean) & np.isfinite(sv)

            if np.sum(valid_mask) > 0:
                viol_pp = np.where((pp_clean > sv) & valid_mask)[0]
                log("PP > SV violations:", len(viol_pp))

                ratio_ok = np.mean((pp_clean <= sv) | (~valid_mask))
                log("PP ≤ SV ratio:", ratio_ok)

                if ratio_ok < 0.95:
                    log("⚠️ WARNING: PP exceeds SV too often")
            else:
                log("⚠️ No valid PP-SV overlap for QC")

    # =========================
    # 8. RHOB CHECK (SAFE VERSION)
    # =========================
    if rhob is not None:
        rhob = np.asarray(rhob, dtype=float)

        log("\n🧪 RHOB CHECK")

        # =========================
        # BASIC STATS (RAW)
        # =========================
        nan_count = np.isnan(rhob).sum()
        inf_count = np.isinf(rhob).sum()

        log("RHOB NaN count:", nan_count)
        log("RHOB Inf count:", inf_count)

        bad_idx = np.where(~np.isfinite(rhob))[0]

        if len(bad_idx) > 0:
            log("Bad RHOB count:", len(bad_idx))
            log("Example bad depth:", depth_m[bad_idx[:10]])

        # =========================
        # CLEAN RHOB
        # =========================
        rhob_clean = rhob.copy()
        mask = np.isfinite(rhob_clean)
        rhob_clean[~mask] = np.nan

        # =========================
        # SAFE STATS
        # =========================
        if np.all(~np.isfinite(rhob_clean)):
            log("⚠️ RHOB all invalid → skip QC")
        else:
            rmin = np.nanmin(rhob_clean)
            rmax = np.nanmax(rhob_clean)

            log("RHOB min/max:", rmin, rmax)

            # =========================
            # PHYSICAL RANGE CHECK (SAFE)
            # =========================
            valid = np.isfinite(rhob_clean)

            if np.sum(valid) > 0:
                low_viol = np.where((rhob_clean < 1800) & valid)[0]
                high_viol = np.where((rhob_clean > 3200) & valid)[0]

                log("RHOB too low:", len(low_viol))
                log("RHOB too high:", len(high_viol))

                ratio_ok = np.mean(
                    ((rhob_clean >= 1800) & (rhob_clean <= 3200)) | (~valid)
                )

                log("RHOB valid ratio:", ratio_ok)

                if ratio_ok < 0.95:
                    log("⚠️ WARNING: RHOB outside physical range too often")
            else:
                log("⚠️ No valid RHOB data for QC")

    # =========================
    # 9. ALIGNMENT CHECK
    # =========================
    log("\n🧪 ALIGNMENT CHECK")

    log("First 5 SV:", sv[:5])
    log("First 5 PH:", ph[:5])

    log("Last 5 SV:", sv[-5:])
    log("Last 5 PH:", ph[-5:])

    # =========================
    # 10. SUMMARY
    # =========================
    log("\n✅ QC COMPLETED")
    log("="*60)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Geomechanics\stress and pore pressure tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "sv_grad_mean": np.mean(sv_grad),
        "ph_sv_violations": len(viol_ph_sv),
        "depth_range": (depth_m.min(), depth_m.max())
    }