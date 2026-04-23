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
        f"CUSTOM_FORMULA_QC_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 QC LOG SAVED: {file_path}")
    return file_path


# =========================================================
# MAIN DEBUG FUNCTION (CUSTOM FORMULA TAB)
# =========================================================
def debug_custom_tab(
    depth_m,
    result,
    formula_name="CUSTOM_FORMULA_QC",
    expr=None,
    base_cols=None
):

    log("\n" + "=" * 60)
    log(f"🚨 {formula_name} DEBUG REPORT")
    log("=" * 60)

    depth_m = np.asarray(depth_m)
    result = np.asarray(result, dtype=float)

    # =========================================================
    # 1. BASIC CHECK
    # =========================================================
    log("\n🧪 BASIC CHECK")

    log("Depth shape:", depth_m.shape)
    log("Result shape:", result.shape)

    assert len(depth_m) == len(result), "Shape mismatch detected!"

    # =========================================================
    # 2. NAN / INF CHECK
    # =========================================================
    log("\n🧪 NAN / INF CHECK")

    log("NaN result:", np.isnan(result).sum())
    log("Inf result:", np.isinf(result).sum())

    if np.all(~np.isfinite(result)):
        log("⚠️ All values invalid → abort QC")
        return

    # =========================================================
    # 3. RESULT RANGE CHECK
    # =========================================================
    log("\n🧪 RANGE CHECK")

    valid = np.isfinite(result)

    rmin = np.nanmin(result)
    rmax = np.nanmax(result)

    log("Result min/max:", rmin, rmax)

    # extreme sanity check
    if rmax > 1e6:
        log("⚠️ Extremely large values detected (>1e6)")

    if rmin < -1e6:
        log("⚠️ Extremely negative values detected (<-1e6)")

    # =========================================================
    # 4. PHYSICAL SANITY CHECK (GENERIC PETRO STYLE)
    # =========================================================
    log("\n🧪 PHYSICAL SANITY CHECK")

    # detect constant curve (bad formula signal)
    std_val = np.nanstd(result)

    log("Std deviation:", std_val)

    if std_val < 1e-6:
        log("⚠️ Flat curve detected → formula may be constant or broken")

    # =========================================================
    # 5. DEPTH CHECK
    # =========================================================
    log("\n🧪 DEPTH CHECK")

    depth_diff = np.diff(depth_m)

    log("Depth min/max:", depth_m.min(), depth_m.max())
    log("dz median:", np.median(depth_diff))

    if not np.all(depth_diff > 0):
        log("❌ Depth not monotonic")

    # =========================================================
    # 6. SNAPSHOT CHECK
    # =========================================================
    log("\n🧪 SNAPSHOT")

    log("First 5 values:", result[:5])
    log("Last 5 values:", result[-5:])

    # =========================================================
    # 7. BASE CURVES COMPARISON (OPTIONAL)
    # =========================================================
    if base_cols is not None:

        log("\n🧪 BASE CURVE CHECK")

        for c in base_cols:
            try:
                arr = np.asarray(c, dtype=float)

                if len(arr) == len(result):

                    corr = np.corrcoef(arr[valid], result[valid])[0, 1]
                    log(f"Correlation vs {c}: {corr}")

            except:
                log(f"⚠️ Could not evaluate correlation for {c}")

    # =========================================================
    # 8. SUMMARY
    # =========================================================
    log("\n✅ QC COMPLETED")
    log("=" * 60)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Petrophysics\cust tab"

    qc_text = "\n".join(log_lines)
    write_qc_log(qc_text, log_dir)

    return {
        "min": rmin,
        "max": rmax,
        "std": std_val,
        "depth_range": (depth_m.min(), depth_m.max())
    }