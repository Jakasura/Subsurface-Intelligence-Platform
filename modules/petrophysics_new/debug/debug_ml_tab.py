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


def write_ml_log(text, base_dir, name="PETRO_ML_QC"):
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
def debug_ml_tab(
    df,
    features,
    target=None,
    task_type="Regression",
    model_name=None,
    X_train=None,
    X_test=None,
    y_train=None,
    y_test=None,
    y_pred=None,
    model=None,
    name="PETRO_ML_QC"
):

    log("\n" + "=" * 80)
    log(f"🧠 {name} DEBUG REPORT")
    log("=" * 80)

    df = df.copy()

    # ==========================================================
    # 1. BASIC DATASET QC
    # ==========================================================
    log("\n🧪 DATASET QC")

    log("Shape:", df.shape)
    log("Features:", len(features))
    log("Target:", target)

    missing_total = df.isna().sum().sum()
    log("Total NaN:", missing_total)

    dup_cols = df.columns[df.columns.duplicated()].tolist()
    log("Duplicate columns:", dup_cols)

    # constant columns
    constant_cols = [c for c in df.columns if df[c].nunique(dropna=True) <= 1]
    log("Constant columns:", constant_cols)

    # ==========================================================
    # 2. FEATURE QC
    # ==========================================================
    log("\n🧪 FEATURE QC")

    numeric_df = df.select_dtypes(include=[np.number])

    corr = numeric_df.corr().abs()

    high_corr_pairs = np.where((corr > 0.95) & (corr < 1.0))
    high_corr_count = len(high_corr_pairs[0]) // 2

    log("High correlation pairs (>0.95):", high_corr_count)

    if len(features) > 0:
        for f in features:
            if f in df.columns:
                log(f"Feature {f} NaN:", df[f].isna().sum())

    # ==========================================================
    # 3. DEPTH / GEO QC (if available)
    # ==========================================================
    log("\n🧪 DEPTH / GEO QC")

    depth_candidates = [c for c in df.columns if "depth" in c.lower()]
    if len(depth_candidates) > 0:
        dcol = depth_candidates[0]
        depth = df[dcol]

        diff = depth.diff()

        log("Depth column:", dcol)
        log("Depth min/max:", np.nanmin(depth), np.nanmax(depth))
        log("Non-monotonic depth:", (diff <= 0).sum())

    # ==========================================================
    # 4. TARGET QC
    # ==========================================================
    if task_type != "Clustering" and target is not None:

        log("\n🧪 TARGET QC")

        y = df[target]

        log("Target NaN:", y.isna().sum())
        log("Target unique classes:", y.nunique())

        if task_type == "Classification":
            class_dist = y.value_counts(normalize=True)
            log("Class imbalance:")
            log(class_dist.to_string())

            minority_ratio = class_dist.min()
            if minority_ratio < 0.1:
                log("⚠️ Severe class imbalance detected")

    # ==========================================================
    # 5. MODEL PERFORMANCE QC
    # ==========================================================
    if y_test is not None and y_pred is not None:

        log("\n🧪 MODEL QC")

        residual = None

        if task_type == "Regression":
            residual = y_test - y_pred

            rmse = np.sqrt(np.mean(residual**2))
            mae = np.mean(np.abs(residual))

            log("RMSE:", rmse)
            log("MAE:", mae)
            log("Residual mean:", np.mean(residual))

            if abs(np.mean(residual)) > 0.1 * np.std(y_test):
                log("⚠️ Bias detected in predictions")

        if task_type == "Classification":
            acc = (y_test == y_pred).mean()
            log("Accuracy:", acc)

    # ==========================================================
    # 6. OVERFITTING CHECK
    # ==========================================================
    log("\n🧪 OVERFITTING CHECK")

    if X_train is not None and X_test is not None:

        log("Train size:", len(X_train))
        log("Test size:", len(X_test))

        if len(X_train) > 0 and len(X_test) > 0:
            ratio = len(X_train) / (len(X_test) + 1e-6)
            log("Train/Test ratio:", ratio)

            if ratio > 5:
                log("⚠️ Possible overfitting risk (high train dominance)")

    # ==========================================================
    # 7. DATA LEAKAGE CHECK
    # ==========================================================
    log("\n🧪 DATA LEAKAGE CHECK")

    if target is not None and target in features:
        log("❌ TARGET included in features → DATA LEAKAGE!")

    if len(features) != len(set(features)):
        log("❌ Duplicate features detected")

    # ==========================================================
    # 8. MODEL INFO
    # ==========================================================
    log("\n🧪 MODEL INFO")

    if model_name:
        log("Model:", model_name)

    if model:
        try:
            log("Model type:", type(model).__name__)
        except:
            pass

    # ==========================================================
    # 9. SUMMARY
    # ==========================================================
    log("\n✅ ML QC COMPLETED")
    log("=" * 80)

    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Petrophysics\ml tab"

    qc_text = "\n".join(log_lines)
    file_path = write_ml_log(qc_text, log_dir)

    return {
        "missing_values": int(missing_total),
        "constant_features": len(constant_cols),
        "high_corr_pairs": high_corr_count,
        "log_file": file_path
    }