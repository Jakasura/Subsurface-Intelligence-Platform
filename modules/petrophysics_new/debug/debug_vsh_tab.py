import os
import numpy as np
import pandas as pd
from datetime import datetime

log_lines = []

# ==========================================================
# LOGGER
# ==========================================================
def log(*args):
    msg = " ".join(map(str, args))
    print(msg)
    log_lines.append(msg)


def write_qc_log(text, base_dir, name="VSH_QC"):
    os.makedirs(base_dir, exist_ok=True)

    date_str = datetime.now().strftime("%Y%m%d")
    time_str = datetime.now().strftime("%H%M%S")

    file_path = os.path.join(
        base_dir,
        f"{name}_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 VSH QC SAVED: {file_path}")
    return file_path


# ==========================================================
# MAIN DEBUG FUNCTION
# ==========================================================
def debug_vsh_tab(
    df,
    gr_col,
    vsh_col=None,
    gr_min=None,
    gr_max=None,
    method=None,
    depth_col=None,
    name="VSH_TAB_QC"
):

    log("\n" + "=" * 70)
    log(f"🧠 {name} DEBUG REPORT")
    log("=" * 70)

    df = df.copy()

    # convert safe
    gr = pd.to_numeric(df[gr_col], errors="coerce")

    # ==========================================================
    # 1. BASIC QC
    # ==========================================================
    log("\n🧪 BASIC QC")

    log("Data shape:", df.shape)
    log("GR NaN:", gr.isna().sum())
    log("GR Inf:", np.isinf(gr).sum())

    log("GR min/max:", np.nanmin(gr), np.nanmax(gr))

    if gr_min is None:
        gr_min = np.nanpercentile(gr, 5)

    if gr_max is None:
        gr_max = np.nanpercentile(gr, 95)

    log("GR_min:", gr_min)
    log("GR_max:", gr_max)

    if gr_min >= gr_max:
        log("❌ Invalid GR window (min >= max)")

    # ==========================================================
    # 2. NORMALIZED GR CHECK
    # ==========================================================
    log("\n🧪 IGR CHECK")

    igrc = (gr - gr_min) / (gr_max - gr_min + 1e-8)
    igrc = np.clip(igrc, 0, 1)

    log("IGR min/max:", np.nanmin(igrc), np.nanmax(igrc))

    if np.any(igrc < 0) or np.any(igrc > 1):
        log("⚠️ IGR out of bounds detected")

    # ==========================================================
    # 3. VSH CHECK (if available)
    # ==========================================================
    if vsh_col is not None and vsh_col in df.columns:

        log("\n🧪 VSH QC")

        vsh = pd.to_numeric(df[vsh_col], errors="coerce")

        log("VSH NaN:", vsh.isna().sum())
        log("VSH min/max:", np.nanmin(vsh), np.nanmax(vsh))

        # range check
        outside = np.where((vsh < 0) | (vsh > 1))[0]
        log("VSH outside [0-1]:", len(outside))

        if len(outside) > 0:
            log("Example depths:", depth_col if depth_col else "N/A")

        # physical sanity
        if np.nanmean((vsh >= 0) & (vsh <= 1)) < 0.95:
            log("⚠️ Too many invalid Vshale values")

    else:
        log("\n⚠️ No VSH column provided (calculation mode only)")

    # ==========================================================
    # 4. METHOD STABILITY CHECK
    # ==========================================================
    if method is not None:
        log("\n🧪 METHOD CHECK")
        log("Method:", method)

        method_expected = {
            "Linear": "Linear scaling",
            "Larionov (Tertiary)": "Exponential shale model",
            "Larionov (Older Rocks)": "Exponential shale model",
            "Clavier": "Non-linear empirical",
            "Steiber": "Hyperbolic model"
        }

        log("Expected behavior:", method_expected.get(method, "Unknown"))

    # ==========================================================
    # 5. DEPTH CHECK
    # ==========================================================
    if depth_col is not None and depth_col in df.columns:

        log("\n🧪 DEPTH QC")

        depth = pd.to_numeric(df[depth_col], errors="coerce")

        d = np.diff(depth)

        log("Depth min/max:", np.nanmin(depth), np.nanmax(depth))
        log("Non-monotonic depth:", np.sum(d <= 0))

        if np.sum(d <= 0) > 0:
            log("⚠️ Depth ordering issue detected")

    # ==========================================================
    # 6. GR-VSH RELATIONSHIP CHECK
    # ==========================================================
    if vsh_col is not None and vsh_col in df.columns:

        log("\n🧪 GR-VSH RELATIONSHIP")

        vsh = pd.to_numeric(df[vsh_col], errors="coerce")

        corr = np.corrcoef(gr.fillna(0), vsh.fillna(0))[0, 1]

        log("GR-VSH correlation:", corr)

        if corr < 0:
            log("⚠️ Negative correlation (unexpected physically)")

    # ==========================================================
    # 7. DISTRIBUTION CHECK
    # ==========================================================
    if vsh_col is not None and vsh_col in df.columns:

        log("\n🧪 DISTRIBUTION QC")

        vsh = pd.to_numeric(df[vsh_col], errors="coerce")

        log("Mean VSH:", np.nanmean(vsh))
        log("Std VSH:", np.nanstd(vsh))

        shale_ratio = np.nanmean(vsh > 0.5)
        log("Shale-dominated ratio (>0.5):", shale_ratio)

        if shale_ratio > 0.9:
            log("⚠️ Over-shaly prediction detected")

    # ==========================================================
    # 8. ALIGNMENT CHECK
    # ==========================================================
    log("\n🧪 ALIGNMENT CHECK")

    log("First 5 GR:", gr.values[:5])

    if vsh_col is not None and vsh_col in df.columns:
        log("First 5 VSH:", df[vsh_col].values[:5])

    # ==========================================================
    # 9. SUMMARY
    # ==========================================================
    log("\n✅ VSH TAB QC COMPLETED")
    log("=" * 70)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Petrophysics\vsh tab"

    qc_text = "\n".join(log_lines)
    file_path = write_qc_log(qc_text, log_dir)

    vsh_valid_ratio = None

    if vsh_col is not None and vsh_col in df.columns:
        vsh_series = pd.to_numeric(df[vsh_col], errors="coerce")
        vsh_valid_ratio = float(np.mean((vsh_series >= 0) & (vsh_series <= 1)))

    return {
        "gr_range": (np.nanmin(gr), np.nanmax(gr)),
        "vsh_valid_ratio": vsh_valid_ratio,
        "log_file": file_path
    }