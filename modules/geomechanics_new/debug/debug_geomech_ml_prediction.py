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


def write_ml_log(text, base_dir, name="GEOMECH_ML_PRED_QC"):
    os.makedirs(base_dir, exist_ok=True)

    date_str = datetime.now().strftime("%Y%m%d")
    time_str = datetime.now().strftime("%H%M%S")

    file_path = os.path.join(
        base_dir,
        f"{name}_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n🧠 ML QC SAVED: {file_path}")
    return file_path


# ==========================================================
# MAIN DEBUG FUNCTION
# ==========================================================
def debug_geomech_ml_prediction(
    df,
    features,
    target,
    model,
    baseline=None,
    X=None,
    name="GEOMECH_ML_PRED_QC"
):

    log("\n" + "=" * 80)
    log(f"🧠 {name} REPORT")
    log("=" * 80)

    df = df.copy()

    # convert safe
    features = list(features)

    # ==========================================================
    # 1. DATASET QC
    # ==========================================================
    log("\n🧪 DATASET QC")

    log("Shape:", df.shape)
    log("Target:", target)
    log("Features:", len(features))

    missing_target = df[target].isna().sum() if target in df.columns else -1
    log("Target NaN:", missing_target)

    missing_features = {f: df[f].isna().sum() for f in features if f in df.columns}
    log("Feature NaN:", missing_features)

    # ==========================================================
    # 2. FEATURE QUALITY
    # ==========================================================
    log("\n🧪 FEATURE QC")

    constant_features = [f for f in features if df[f].nunique() <= 1]
    log("Constant features:", constant_features)

    if len(features) > 1:
        corr = df[features].corr().abs()
        high_corr = np.where((corr > 0.95) & (corr < 1.0))
        log("High correlation pairs:", len(high_corr[0]) // 2)

    # ==========================================================
    # 3. MODEL SANITY
    # ==========================================================
    log("\n🧪 MODEL QC")

    try:
        log("Model type:", type(model).__name__)
    except:
        log("Model type: Unknown")

    # baseline check
    if baseline is not None:
        log("Baseline shape:", np.shape(baseline))

        if np.any(np.isnan(baseline)):
            log("❌ NaN detected in baseline prediction")

        log("Baseline min/max:", np.nanmin(baseline), np.nanmax(baseline))

    # ==========================================================
    # 4. PREDICTION STABILITY CHECK
    # ==========================================================
    log("\n🧪 PREDICTION STABILITY")

    try:
        if X is not None:
            pred = model.predict(X)

            log("Prediction shape:", pred.shape)
            log("Pred min/max:", np.nanmin(pred), np.nanmax(pred))

            if baseline is not None:
                diff = pred - baseline
                log("Prediction drift mean:", np.nanmean(diff))
                log("Prediction drift std:", np.nanstd(diff))

                if np.nanstd(diff) > np.nanstd(baseline) * 2:
                    log("⚠️ Model instability detected (high variance drift)")
    except Exception as e:
        log("Prediction error:", str(e))

    # ==========================================================
    # 5. PER-FEATURE IMPACT SANITY
    # ==========================================================
    log("\n🧪 FEATURE IMPACT QC")

    if baseline is not None and X is not None:
        for f in features:
            try:
                X_mod = X.copy()
                X_mod[f] = X_mod[f].mean()

                perturbed = model.predict(X_mod)
                impact = np.nanmean(np.abs(baseline - perturbed))

                log(f"{f} impact:", impact)

                if impact == 0:
                    log(f"⚠️ Feature {f} has ZERO influence")
            except Exception as e:
                log(f"{f} error:", str(e))

    # ==========================================================
    # 6. GEOLOGICAL SANITY CHECK
    # ==========================================================
    log("\n🧪 GEO SANITY CHECK")

    depth_cols = [c for c in df.columns if "depth" in c.lower()]
    if depth_cols:
        dcol = depth_cols[0]
        depth = df[dcol].values

        log("Depth range:", np.nanmin(depth), np.nanmax(depth))

        d_diff = np.diff(depth)
        log("Non-monotonic depth:", np.sum(d_diff <= 0))

    # ==========================================================
    # 7. OUTPUT QUALITY CHECK
    # ==========================================================
    log("\n🧪 OUTPUT QC")

    if baseline is not None:
        extreme = np.sum(np.abs(baseline) > np.nanpercentile(np.abs(baseline), 99))
        log("Extreme prediction count:", extreme)

    # ==========================================================
    # 8. SUMMARY
    # ==========================================================
    log("\n✅ ML PREDICTION QC COMPLETED")
    log("=" * 80)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Geomechanics\geomech ml tab"

    qc_text = "\n".join(log_lines)
    file_path = write_ml_log(qc_text, log_dir)

    return {
        "missing_target": missing_target,
        "constant_features": len(constant_features),
        "log_file": file_path
    }