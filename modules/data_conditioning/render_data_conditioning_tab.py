import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go

from scipy.ndimage import gaussian_filter1d
from scipy.signal import savgol_filter
import scipy.stats as stats
from statsmodels.nonparametric.smoothers_lowess import lowess
from sklearn.ensemble import IsolationForest
from utils.render_cards import render_cards
from utils.state_manager import (
    get_masked_df,
    inherit_unit,
    merge_df,
    get_meta,
    set_meta,
    get_grouped_curve_options
)

# =========================
# HELPER FUNCTIONS
# =========================
def hampel_filter(series, window_size=7, n_sigma=3):
    x = series.copy()
    k = 1.4826

    rolling_median = x.rolling(window_size, center=True).median()
    mad = (x - rolling_median).abs().rolling(window_size, center=True).median()
    mad = mad.fillna(method="bfill").fillna(method="ffill")
    threshold = n_sigma * k * mad

    threshold = n_sigma * k * mad
    outlier = (x - rolling_median).abs() > threshold

    x[outlier] = rolling_median[outlier]
    return x

def compute_qc_metrics(df):
    numeric = df.select_dtypes(include="number")

    # 1. completeness
    completeness = 1 - numeric.isna().mean()

    # 2. uniqueness score
    uniqueness = numeric.nunique() / len(numeric)

    # 3. noise proxy (std/mean ratio)
    noise = numeric.std() / (numeric.median().abs() + 1e-6)
    noise_score = 1 / (1 + noise)

    # 4. anomaly detection
    numeric_filled = numeric.replace([np.inf, -np.inf], np.nan).dropna(axis=1, how="all")

    if len(numeric_filled) < 10:
        mask = np.zeros(len(numeric), dtype=bool)
    else:
        iso = IsolationForest(contamination=0.02, random_state=42)
        mask = iso.fit_predict(numeric_filled.fillna(numeric_filled.median())) == -1
    anomaly_score = 1 - (mask.sum() / len(numeric))

    # normalize
    qc_score = (
        completeness.mean() +
        uniqueness.mean() +
        noise_score.mean() +
        anomaly_score
    ) / 4

    return qc_score, mask, completeness, uniqueness, noise_score

def make_new_name(prefix, col):
    prefix = prefix.strip().upper()
    if col.startswith(prefix + "_"):
        return col  # prevent double prefix
    return f"{prefix}_{col}"

def depth_integrity_check(df):
    if "DEPTH" not in df.columns:
        return 0, ["No depth column"]

    d = df["DEPTH"].dropna()

    issues = []

    # monotonic check
    if not d.is_monotonic_increasing:
        issues.append("Depth not monotonic")

    # duplicate
    if d.duplicated().sum() > 0:
        issues.append("Duplicate depth detected")

    # step irregularity
    diff = d.diff().dropna()
    if diff.std() > diff.median() * 0.5:
        issues.append("Irregular depth sampling")

    score = max(0, 1 - len(issues) * 0.3)

    return score, issues

def get_active_depth():
    if st.session_state.get("use_resampled_depth", False):
        return st.session_state["df_resampled"]["DEPTH"]
    return st.session_state["df_raw_aligned"]["DEPTH"]

def generate_recommendations(df):
    rec = {}

    numeric_df = df.select_dtypes(include="number")

    for col in numeric_df.columns:
        series = numeric_df[col]
        issues = []

        missing_ratio = series.isna().mean()
        nunique = series.nunique()
        mean_val = series.mean()
        std_val = series.std()

        # =========================
        # 1. MISSING DATA
        # =========================
        if missing_ratio > 0.3:
            issues.append({
                "type": "Missing Data",
                "severity": "HIGH",
                "msg": "Severe missing intervals detected. Interpolation strongly recommended."
            })
        elif missing_ratio > 0.2:
            issues.append({
                "type": "Missing Data",
                "severity": "MEDIUM",
                "msg": "Moderate missing values. Consider interpolation or log QC check."
            })

        # =========================
        # 2. FLAT / CONSTANT LOG
        # =========================
        if nunique < 10:
            issues.append({
                "type": "Signal Quality",
                "severity": "HIGH",
                "msg": "Very low variability. Possible tool failure or dead channel."
            })
        elif nunique < 30:
            issues.append({
                "type": "Signal Quality",
                "severity": "LOW",
                "msg": "Low variability detected. Validate logging response."
            })

        # =========================
        # 3. NOISE
        # =========================
        if np.abs(mean_val) > 1e-6:
            noise_ratio = std_val / (np.abs(mean_val) + 1e-6)

            if noise_ratio > 1.5:
                issues.append({
                    "type": "Noise",
                    "severity": "HIGH",
                    "msg": "High noise level. Strong smoothing recommended (Savitzky / Gaussian)."
                })
            elif noise_ratio > 1:
                issues.append({
                    "type": "Noise",
                    "severity": "MEDIUM",
                    "msg": "Moderate noise detected. Apply filtering recommended."
                })

        # =========================
        # 4. SPIKES
        # =========================
        if len(series) > 3:
            diff = series.diff().abs().mean()

            if diff > std_val * 1.5:
                issues.append({
                    "type": "Spikes",
                    "severity": "HIGH",
                    "msg": "Strong spike activity detected. Hampel filter strongly recommended."
                })
            elif diff > std_val:
                issues.append({
                    "type": "Spikes",
                    "severity": "MEDIUM",
                    "msg": "Spike activity detected. Consider Hampel filtering."
                })

        if issues:
            rec[col] = issues

    return rec

def industry_smooth_v2(series, frac=0.06, it=2, robust=True):
    s = series.copy()

    s = s.replace([np.inf, -np.inf], np.nan)
    s = s.interpolate(limit_direction="both")

    x = np.arange(len(s))

    smoothed = lowess(
        s.values,
        x,
        frac=frac,
        it=it if robust else 0,
        return_sorted=False
    )

    return pd.Series(smoothed, index=s.index)

def gaussian_smooth(series, sigma=2.0, preserve_edges=True):
    s = series.copy()
    s = s.interpolate(limit_direction="both")

    sm = gaussian_filter1d(s.values, sigma=sigma)

    if preserve_edges:
        # blend edge preservation (industry trick)
        n = len(s)
        edge = int(0.05 * n)

        sm[:edge] = s.values[:edge]
        sm[-edge:] = s.values[-edge:]

    return pd.Series(sm, index=s.index)

def savgol_smooth(series, window=11, poly=2):
    s = series.copy().interpolate(limit_direction="both")

    if len(s) <= window:
        return s

    # ensure odd window
    if window % 2 == 0:
        window += 1

    return pd.Series(
        savgol_filter(s.values, window, poly),
        index=s.index
    )

def hybrid_smoothing(series, strength=0.5):
    """
    Multi-stage industry smoothing:
    - Hampel pre-clean
    - LOWESS trend extraction
    - Gaussian noise reduction
    """

    x = series.copy()

    # 1. pre-clean spike
    x = hampel_filter(x, window_size=7)

    # 2. trend (LOWESS)
    trend = industry_smooth_v2(x, frac=0.05 + strength*0.1)

    # 3. noise residual
    residual = x - trend
    noise = gaussian_filter1d(residual.values, sigma=1.5)

    return pd.Series(trend + noise * (1 - strength), index=x.index)

def safe_pick_curve(options, df):
    """
    - kalau header kepilih → fallback ke curve pertama
    - kalau invalid → fallback ke numeric curve pertama
    """

    valid_cols = df.select_dtypes(include="number").columns.tolist()

    # fallback utama
    fallback = None
    for c in valid_cols:
        if c not in ["DEPTH", "DEPT", "MD"]:
            fallback = c
            break

    if fallback is None:
        return None

    # kalau options kosong
    if not options:
        return fallback

    # kalau user pilih header / invalid
    if isinstance(options[0], str):
        for opt in options:
            if opt in valid_cols:
                return opt

    return fallback

def qc_status(val, thresholds):
    if val < thresholds[0]:
        return "🟢 Good"
    elif val < thresholds[1]:
        return "🟠 Moderate"
    return "🔴 Poor"

def enrich_recommendations(recs, global_context):
    for col, issues in recs.items():
        for issue in issues:

            # BOOST severity based on global QC
            if global_context["qc_score"] < 0.6 and issue["severity"] == "MEDIUM":
                issue["severity"] = "HIGH"
                issue["msg"] += " (amplified due to low global QC)"

            if global_context["anomaly_rate"] > 0.05 and issue["type"] == "Spikes":
                issue["msg"] += " (correlated with system-wide anomaly spike)"

    return recs

def save_conditioning_output(
    df_clean: pd.DataFrame,
    selected_col: str,
    created_cols: list,
    custom_prefix: str,
    config: dict,
    qc_package: dict,
    depth_mode: str,
):

    if df_clean is None or df_clean.empty:
        st.warning("Save aborted: df_clean is empty or invalid")
        return

    st.session_state["df_clean"] = df_clean.copy()
    st.session_state["df_clean_preview"] = df_clean.copy()
    st.session_state["created_cols"] = created_cols

    set_meta("df_clean_version", "v1")
    set_meta("conditioning_config", config)
    set_meta("conditioning_qc", qc_package)
    set_meta("conditioning_active_curve", selected_col)

    set_meta("data_state", {
        "source": "conditioning",
        "has_clean": True,
        "row_count": len(df_clean),
        "col_count": len(df_clean.columns),
    })
    set_meta("conditioning_trace", {
        "prefix": custom_prefix,
        "created_cols": created_cols,
        "target_curve": selected_col,
        "depth_mode": depth_mode
    })

    merge_df(df_clean, source="data_conditioning", overwrite=True)
    set_meta("curve_groups_updated", True)

    st.success("✅ Conditioning results saved successfully")

# =========================
# MAIN TAB
# =========================
def render_data_conditioning_tab():
    options = get_grouped_curve_options()
    df_clean = None

    df_raw = get_masked_df()

    # ALWAYS USE RAW AS SOURCE
    df = df_raw.copy()

    # FORCE DEPTH RANGE FROM WELL INFO
    well_info = get_meta("well_info", {})

    start_depth = well_info.get("Top Depth")
    end_depth = well_info.get("Bottom Depth")

    if "DEPTH" in df.columns and start_depth is not None and end_depth is not None:
        df = df[(df["DEPTH"] >= start_depth) & (df["DEPTH"] <= end_depth)]
    if df_raw.empty:
        st.warning("No LAS data available")
        return

    # ================================
    # FORCE DEPTH COLUMN DETECTION
    # ================================
    if "DEPTH" in df.columns:
        depth = df["DEPTH"]
    else:
        depth = df.index

    tab_overview, tab_processing, tab_visualization = st.tabs([
        "📊 Overview",
        "⚙️ Processing",
        "👀 Visualization"
    ])

    # =========================================================
    # 1. QC OVERVIEW
    # =========================================================
    with tab_overview:
        st.header("📊 Data QC Overview")
        if "DEPTH" in df.columns:
            depth_series = df["DEPTH"]
        else:
            depth_series = pd.Series(df.index)
        exclude_cols = ["DEPTH", "DEPT", "MD"]

        numeric_cols = [
            c for c in df.select_dtypes(include="number").columns
            if c not in exclude_cols
        ]

        qc_summary = pd.DataFrame({
            "Missing %": df[numeric_cols].isna().mean() * 100,
            "Unique Values": df[numeric_cols].nunique(),
        })

        st.dataframe(qc_summary, use_container_width=True)

        # ADD REAL DEPTH INFO
        st.markdown("### 🧭 Depth Information")
        depth_series = df["DEPTH"] if "DEPTH" in df.columns else df.index

        st.info(f"""
        Start Depth: {depth_series.min()}
        End Depth: {depth_series.max()}
        Samples: {len(depth_series)}
        """)
        st.divider()
        st.header("📊 QC INTELLIGENCE OVERVIEW")

        # =========================
        # QC COMPUTATION (MUST FIRST)
        # =========================
        qc_score, anomaly_mask, completeness, uniqueness, noise_score = compute_qc_metrics(df)
        depth_score, depth_issues = depth_integrity_check(df)

        anomaly_ratio = anomaly_mask.mean() * 100
        noise_level = (1 - noise_score.mean()) * 100

        # =========================
        # GLOBAL QC CONTEXT ENGINE
        # =========================
        global_context = {
            "qc_score": qc_score,
            "anomaly_rate": anomaly_mask.mean(),
            "depth_score": depth_score,
            "noise_level": (1 - noise_score.mean()),
            "severity_bias": (
                "HIGH" if qc_score < 0.6
                else "MEDIUM" if qc_score < 0.8
                else "LOW"
            )
        }

        qc_cards = {
            "QC SCORE": f"{qc_score*100:.1f} / 100",
            "QC STATUS": qc_status(qc_score, [0.6, 0.8]),
            "DEPTH INTEGRITY": f"{depth_score*100:.1f} %",
            "ANOMALY RATE": f"{anomaly_ratio:.2f} %",
            "NOISE LEVEL": f"{noise_level:.2f} %"
        }
        render_cards(qc_cards, cols_per_row=5)

        st.subheader("🚨 Data Quality Warnings (AI Grouped Insights)")

        warnings = []

        if qc_score < 0.6:
            worst_curve = df[numeric_cols].std().idxmax()  # proxy root cause
            warnings.append({
                "type": "QC Score",
                "severity": "HIGH",
                "msg": f"Low QC score → dataset unreliable (likely driven by {worst_curve})",
                "source": "global_qc"
            })

        if anomaly_mask.mean() > 0.05:
            warnings.append({
                "type": "Anomaly",
                "severity": "MEDIUM",
                "msg": "High anomaly rate detected"
            })

        for issue in depth_issues:
            warnings.append({
                "type": "Depth Integrity",
                "severity": "HIGH",
                "msg": issue
            })

        recs = enrich_recommendations(generate_recommendations(df), global_context)
        # =========================
        # CROSS-LINK INSIGHT ENGINE
        # =========================
        top_risk_curve = None
        max_issues = 0

        for col, issues in recs.items():
            if len(issues) > max_issues:
                max_issues = len(issues)
                top_risk_curve = col

        st.info(f"🧠 Root Risk Curve: **{top_risk_curve}** (highest concentration of QC issues)")

        grouped = {
            "HIGH": [],
            "MEDIUM": [],
            "LOW": []
        }

        for w in warnings:
            grouped[w["severity"]].append(w)


        # =========================
        # SUMMARY INSIGHT PANEL
        # =========================
        total = len(warnings)

        qc_summary_cards = {
            "TOTAL ISSUES": total,
            "HIGH RISK": len(grouped["HIGH"]),
            "MEDIUM RISK": len(grouped["MEDIUM"]),
            "LOW RISK": len(grouped["LOW"])
        }

        render_cards(qc_summary_cards, cols_per_row=4)

        if len(grouped["HIGH"]) == 0:
            st.success("Dataset is structurally stable with no critical issues detected.")
        else:
            st.error(
                f"Critical issues detected — immediate attention required.\n"
                f"Main driver: {top_risk_curve} | QC Score: {qc_score:.2f}"
            )

        # =========================
        # EXPANDERS BY SEVERITY
        # =========================
        ICON = {
            "HIGH": "🔴",
            "MEDIUM": "🟠",
            "LOW": "🟡"
        }

        for severity in ["HIGH", "MEDIUM", "LOW"]:

            items = grouped[severity]
            if not items:
                continue

            with st.expander(f"{ICON[severity]} {severity} Severity ({len(items)})", expanded=(severity=="HIGH")):

                for w in items:
                    if severity == "HIGH":
                        st.error(f"📌 {w['type']} → {w['msg']}")
                    elif severity == "MEDIUM":
                        st.warning(f"📌 {w['type']} → {w['msg']}")
                    else:
                        st.info(f"📌 {w['type']} → {w['msg']}")

        st.subheader("🧭 System Intelligence Summary")

        st.write(
            f"""
            - Global QC Status: {qc_status(qc_score, [0.6, 0.8])}
            - Primary Risk Driver: {top_risk_curve}
            - Anomaly Pressure: {anomaly_ratio:.2f}%
            - Depth Stability: {depth_score:.2f}
            """
        )

        st.subheader("🧠 Auto Recommendations (Intelligent QC Insights)")
    
        # =========================
        # ICON MAP (EXTENSIBLE)
        # =========================
        ICON_SEVERITY = {
            "HIGH": "🔴",
            "MEDIUM": "🟠",
            "LOW": "🟡"
        }

        ICON_TYPE = {
            "Missing Data": "📉",
            "Signal Quality": "📊",
            "Noise": "🌊",
            "Spikes": "⚡",
            "Default": "🧠"
        }

        if not recs:
            st.success("No data quality issues detected. Dataset is clean 👍")

        else:
            # =========================
            # SUMMARY HEADER (OPTIONAL)
            # =========================
            total_issues = sum(len(v) for v in recs.values())
            st.info(f"🧪 Total Curves with Issues: {len(recs)} | Total Findings: {total_issues}")

            # =========================
            # LOOP CURVES (EXPANDER PER CURVE)
            # =========================
            with st.expander("🔍 View Detailed Recommendations", expanded=False):
                for col, issues in recs.items():

                    # hitung severity dominan
                    high = sum(1 for i in issues if i["severity"] == "HIGH")
                    med = sum(1 for i in issues if i["severity"] == "MEDIUM")

                    if high > 0:
                        status_icon = "🔴"
                    elif med > 0:
                        status_icon = "🟠"
                    else:
                        status_icon = "🟡"

                    with st.expander(
                        f"{status_icon} {col}  |  {len(issues)} issue(s)",
                        expanded=False
                    ):

                        # =========================
                        # ISSUE LIST
                        # =========================
                        for issue in issues:

                            severity = issue["severity"]
                            msg = issue["msg"]
                            itype = issue["type"]

                            icon_sev = ICON_SEVERITY.get(severity, "⚪")
                            icon_type = ICON_TYPE.get(itype, ICON_TYPE["Default"])

                            label = f"{icon_sev} {severity}   {icon_type} {itype}"

                            if severity == "HIGH":
                                st.error(f"{label}\n→ {msg}")

                            elif severity == "MEDIUM":
                                st.warning(f"{label}\n→ {msg}")

                            else:
                                st.info(f"{label}\n→ {msg}")

        qc_package = {
            "qc_score": float(qc_score),
            "depth_score": float(depth_score),
            "anomaly_ratio": float(anomaly_mask.mean()),
            "warnings": warnings,
            "recommendations": recs,
            "source": "data_conditioning"
        }

        set_meta("qc_results", qc_package)
    # =========================================================
    # 2. RESAMPLING
    # =========================================================
    with tab_processing:
        options_all = options

        # ambil curve valid saja untuk fallback
        valid_cols = df.select_dtypes(include="number").columns.tolist()
        valid_cols = [c for c in valid_cols if c not in ["DEPTH", "DEPT", "MD"]]

        default_curve = valid_cols[0] if len(valid_cols) > 0 else None
        st.subheader("Select Curve for Conditioning")
        selected_col = st.selectbox(
            "Select Curve to Process",
            options_all,
            label_visibility="collapsed",
            index=0
        )
        if selected_col not in valid_cols:
            st.warning(f"Selected item '{selected_col}' is a group header, not a valid curve. Please select a valid curve.")
            selected_col = default_curve

        st.subheader("📏 Depth Resampling")
        use_resampling = st.checkbox("Enable Depth Resampling")
        df_working = df.copy()

        # =========================
        # DEPTH RESAMPLING PIPELINE (STANDALONE FIX)
        # =========================
        if use_resampling and "DEPTH" in df_working.columns:
            step = st.selectbox("Depth Step", ["0.1", "0.5", "1.0"], index=0)
            step_val = float(step)
            interp_method = st.selectbox(
                "Interpolation Method",
                ["linear", "spline", "polynomial"],
                index=0
            )
            depth_new = np.arange(
                df_working["DEPTH"].min(),
                df_working["DEPTH"].max(),
                step_val
            )

            df_resampled = pd.DataFrame({"DEPTH": depth_new})

            numeric_cols = df_working.select_dtypes(include="number").columns
            numeric_cols = [c for c in numeric_cols if c != "DEPTH"]

            for col in numeric_cols:
                if interp_method == "linear":
                    df_resampled[col] = np.interp(
                        depth_new,
                        df_working["DEPTH"],
                        df_working[col]
                    )

                elif interp_method in ["spline", "polynomial"]:
                    df_resampled[col] = (
                        df_working.set_index("DEPTH")[col]
                        .reindex(depth_new)
                        .interpolate(method="linear")
                        .values
                    )

            df_working = df_resampled
            st.session_state["df_raw_aligned"] = df.copy()
            st.session_state["df_resampled"] = df_working.copy()
            st.session_state["use_resampled_depth"] = use_resampling
            st.success("📏 Depth resampling applied")

        # =========================================================
        # GAP FILLING
        # =========================================================
        st.subheader("🕳 Gap Filling")

        gap_method = st.selectbox(
            "Gap Filling Method",
            [
                "None",
                "Linear",
                "Spline",
                "Polynomial",
                "Forward Fill",
                "Backward Fill"
            ],
            index=0
        )

        max_gap = st.number_input(
            "Maximum Consecutive Missing Samples",
            min_value=1,
            max_value=10000,
            value=20,
            step=1,
            help="Large gaps exceeding this limit will remain untouched."
        )

        # =========================
        # QUICK PREVIEW
        # =========================
        if selected_col in df_working.columns:
            series_preview = df_working[selected_col]
            missing_before = int(series_preview.isna().sum())
            filled_preview = series_preview.copy()

            try:

                if gap_method == "Linear":
                    filled_preview = filled_preview.interpolate(
                        method="linear",
                        limit=max_gap
                    )

                elif gap_method == "Spline":
                    filled_preview = filled_preview.interpolate(
                        method="spline",
                        order=2,
                        limit=max_gap
                    )

                elif gap_method == "Polynomial":
                    filled_preview = filled_preview.interpolate(
                        method="polynomial",
                        order=2,
                        limit=max_gap
                    )

                elif gap_method == "Forward Fill":
                    filled_preview = filled_preview.ffill(limit=max_gap)

                elif gap_method == "Backward Fill":
                    filled_preview = filled_preview.bfill(limit=max_gap)

            except Exception:
                pass

            missing_after = int(filled_preview.isna().sum())

            gap_cards = {
                "MISSING BEFORE": missing_before,
                "MISSING AFTER": missing_after,
                "FILLED SAMPLES": missing_before - missing_after
            }

            render_cards(gap_cards, cols_per_row=3)
        # =========================================================
        # 3. DENOISING
        # =========================================================
        st.subheader("🧠 Smoothing Control Panel")

        smoothing_method = st.multiselect(
            "Select Smoothing Methods",
            ["MA", "Gaussian", "Savitzky-Golay", "LOWESS", "Adaptive Hybrid"],
            default=["LOWESS"]
        )

        smoothing_strength = st.slider(
            "Smoothing Strength",
            0.1, 1.0, 0.5
        )

        window = st.slider("Base Window Size", 3, 25, 7)
        poly_order = st.slider("Polynomial Order (SavGol)", 2, 5, 2)
        gaussian_sigma = st.slider("Gaussian Sigma", 0.5, 5.0, 2.0)
        lowess_frac = st.slider("LOWESS Fraction", 0.01, 0.2, 0.06)
        edge_preservation = st.checkbox("Edge Preservation (recommended)", True)

        # =========================================================
        # 4. SPIKE REMOVAL
        # =========================================================
        st.subheader("⚡ Outlier Handling")

        use_hampel = st.checkbox("Hampel Filter (robust median spike removal)")
        use_zclip = st.checkbox("Z-Score Clipping (statistical bounding)")

        z_thresh = st.slider("Z-score Threshold", 1.0, 5.0, 3.0)

        # =========================================================
        # 5. NORMALIZATION
        # =========================================================
        st.subheader("📐 Normalization")

        norm_method = st.selectbox(
            "Method",
            ["None", "RobustScaler", "StandardScaler", "MinMaxScaler"]
        )

        custom_prefix = st.text_input(
            "Output Curve Prefix",
            value="CLEAN",
            help="All processed curves will be prefixed to avoid overwriting LAS curves"
        ).strip().upper()
        # =========================================================
        # APPLY PIPELINE
        # =========================================================
        if st.button("🚀 Run Conditioning Pipeline"):

            df_clean = df_working.copy()
            created_cols = []

            target_cols = [selected_col]

            # =========================
            # DENOISING
            # =========================
            generated_map = {}

            for target_col in target_cols:
                src = df_clean[target_col]
                outputs = []

                # =========================
                # GAP FILLING
                # =========================
                try:

                    if gap_method == "Linear":
                        src = src.interpolate(
                            method="linear",
                            limit=max_gap
                        )

                    elif gap_method == "Spline":
                        src = src.interpolate(
                            method="spline",
                            order=2,
                            limit=max_gap
                        )

                    elif gap_method == "Polynomial":
                        src = src.interpolate(
                            method="polynomial",
                            order=2,
                            limit=max_gap
                        )

                    elif gap_method == "Forward Fill":
                        src = src.ffill(limit=max_gap)

                    elif gap_method == "Backward Fill":
                        src = src.bfill(limit=max_gap)

                except Exception as e:
                    st.warning(
                        f"Gap filling failed for {target_col}: {e}"
                    )

                if gap_method != "None":

                    gap_col = make_new_name(
                        custom_prefix,
                        f"{target_col}_GAPFILL"
                    )

                    df_clean[gap_col] = src

                    inherit_unit(gap_col, target_col)

                    created_cols.append(gap_col)

                if "MA" in smoothing_method:
                    col = make_new_name(custom_prefix, f"{target_col}_MA")
                    df_clean[col] = src.rolling(window, min_periods=1, center=True).mean()

                    inherit_unit(col, target_col)
                    created_cols.append(col)

                if "Gaussian" in smoothing_method:
                    col = make_new_name(custom_prefix, f"{target_col}_GAUSS")
                    clean = src.interpolate(limit_direction="both")
                    df_clean[col] = gaussian_filter1d(clean, sigma=gaussian_sigma)

                    inherit_unit(col, target_col)
                    created_cols.append(col)

                if "Savitzky-Golay" in smoothing_method:
                    col = make_new_name(custom_prefix, f"{target_col}_SAVGOL")
                    clean = src.interpolate(limit_direction="both")

                    win = window if window % 2 == 1 else window + 1

                    if len(clean) > win:
                        df_clean[col] = savgol_filter(clean, win, poly_order)
                        inherit_unit(col, target_col)
                        created_cols.append(col)

                if "LOWESS" in smoothing_method:
                    col = make_new_name(custom_prefix, f"{target_col}_LOWESS")
                    x = np.arange(len(src))
                    clean = src.interpolate(limit_direction="both")

                    df_clean[col] = lowess(
                        clean.values,
                        x,
                        frac=lowess_frac,
                        it=2,
                        return_sorted=False
                    )

                    inherit_unit(col, target_col)
                    created_cols.append(col)

                if "Adaptive Hybrid" in smoothing_method:
                    col = make_new_name(custom_prefix, f"{target_col}_HYBRID")
                    df_clean[col] = hybrid_smoothing(src, smoothing_strength)

                    inherit_unit(col, target_col)
                    created_cols.append(col)

                # ================= HAMPEL (OK)
                if use_hampel:
                    col = make_new_name(custom_prefix, f"{target_col}_HAMP")
                    df_clean[col] = hampel_filter(src, window)
                    inherit_unit(col, target_col)
                    created_cols.append(col)
                    outputs.append(col)
                    created_cols.append(col)

                # ================= Z-CLIP (UPGRADED → MEDIAN MAD)
                if use_zclip:
                    col = make_new_name(custom_prefix, f"{target_col}_CLIP")

                    med = src.median()
                    mad = (src - med).abs().median()
                    scale = 1.4826 * mad if mad > 0 else src.std()

                    df_clean[col] = src.clip(med - z_thresh * scale, med + z_thresh * scale)
                    inherit_unit(col, target_col)
                    created_cols.append(col)
                    outputs.append(col)
                    created_cols.append(col)

                generated_map[target_col] = outputs

            # NORMALIZATION
            norm_inputs = created_cols.copy()

            if norm_method != "None":
                for col in norm_inputs:
                    src2 = df_clean[col]

                    norm_col = make_new_name(custom_prefix, f"{col}_{norm_method.upper()}")

                    if norm_method == "RobustScaler":
                        med = src2.median()
                        iqr = src2.quantile(0.75) - src2.quantile(0.25)
                        df_clean[norm_col] = (src2 - med) / (iqr + 1e-6)

                    elif norm_method == "StandardScaler":
                        df_clean[norm_col] = (src2 - src2.mean()) / (src2.std() + 1e-6)

                    elif norm_method == "MinMaxScaler":
                        df_clean[norm_col] = (src2 - src2.min()) / (src2.max() - src2.min() + 1e-6)
                    inherit_unit(col, target_col)
                    created_cols.append(col)
                    created_cols.append(norm_col)

            config = {
                "window": window,
                "filters": {
                    "smoothing_methods": smoothing_method,
                    "gaussian_sigma": gaussian_sigma,
                    "lowess_frac": lowess_frac,
                    "poly_order": poly_order,
                    "edge_preservation": edge_preservation
                },
                "norm_method": norm_method,
                "z_thresh": z_thresh
            }

            depth_mode = "resampled" if st.session_state.get("use_resampled_depth", False) else "raw"

            qc_package = st.session_state.get("qc_results", {
                "qc_score": None,
                "depth_score": None,
                "anomaly_ratio": None,
                "warnings": [],
                "recommendations": {},
                "source": "data_conditioning"
            })

            safe_target_curve = selected_col if selected_col in df_clean.columns else None
            if safe_target_curve is None and len(valid_cols) > 0:
                safe_target_curve = valid_cols[0]

            save_conditioning_output(
                df_clean=df_clean,
                selected_col=safe_target_curve,
                created_cols=created_cols,
                custom_prefix=custom_prefix,
                config=config,
                qc_package=qc_package,
                depth_mode=depth_mode
            )

            st.session_state["df_clean_preview"] = df_clean

    with tab_visualization:
        sub1, sub2, sub3 = st.tabs([
            "👀 Preview",
            "📊 Comparison",
            "📈 Statistics"
        ])
        # =========================
        # 6. TABLE COMPARISON (BEFORE VS AFTER)
        # =========================
        output_cols = []
        df_out = st.session_state.get("df_clean_preview", None)

        if df_out is not None:
            output_cols = [
                c for c in df_out.columns
                if c.startswith(custom_prefix)
            ]

            # fallback kalau prefix tidak ada
            if len(output_cols) == 0:
                output_cols = [
                    c for c in df_out.select_dtypes(include="number").columns
                    if c != "DEPTH"
                ]
        with sub2:
            # =========================
            # TABLE 1: INPUT vs OUTPUT CURVE
            # =========================
            st.subheader("📊 Data Comparison Table (Input vs All Outputs)")

            if selected_col in df_raw.columns and len(output_cols) > 0:

                use_resampling = st.session_state.get("use_resampled_depth", False)

                # =========================
                # DEPTH SOURCE (SINGLE TRUTH)
                # =========================
                if use_resampling and "df_resampled" in st.session_state:
                    depth = st.session_state["df_resampled"]["DEPTH"].values
                    df_base = st.session_state["df_raw_aligned"]
                else:
                    depth = df_raw["DEPTH"].values
                    df_base = df_raw

                comparison_df = pd.DataFrame()
                comparison_df["DEPTH"] = depth

                # =========================
                # INPUT CURVE (ALIGNED)
                # =========================
                if use_resampling:
                    comparison_df[selected_col] = np.interp(
                        depth,
                        df_raw["DEPTH"],
                        df_raw[selected_col]
                    )
                else:
                    comparison_df[selected_col] = df_raw[selected_col].values

                # =========================
                # OUTPUT CURVES (SAFE ALIGNMENT)
                # =========================
                for col in output_cols:
                    if col in df_out.columns:
                        if len(df_out) == len(depth):
                            comparison_df[col] = df_out[col].values
                        else:
                            # fallback safety alignment
                            comparison_df[col] = np.interp(
                                depth,
                                df_raw["DEPTH"],
                                df_out[col]
                            )

                st.dataframe(comparison_df, use_container_width=True, hide_index=True)

            else:
                st.warning("Processed curves are not available for comparison.")

        # =========================
        # TABLE 2: STATISTICAL COMPARISON
        # =========================
        with sub3:
            st.subheader("📈 Statistical Comparison (Before vs All Outputs)")

            if selected_col in df_raw.columns and len(output_cols) > 0:

                input_series = df_raw[selected_col]

                def safe_skew(x):
                    return stats.skew(x.dropna()) if len(x.dropna()) > 3 else np.nan

                def safe_kurt(x):
                    return stats.kurtosis(x.dropna()) if len(x.dropna()) > 3 else np.nan

                def make_stats(series):
                    return [
                        series.mean(),
                        series.std(),
                        series.min(),
                        series.max(),
                        series.isna().mean() * 100,
                        series.quantile(0.25),
                        series.quantile(0.5),
                        series.quantile(0.75),
                        safe_skew(series),
                        safe_kurt(series),
                    ]

                metrics = [
                    "Mean",
                    "Std",
                    "Min",
                    "Max",
                    "Missing %",
                    "P25",
                    "Median",
                    "P75",
                    "Skewness",
                    "Kurtosis"
                ]

                # =========================
                # BUILD TABLE
                # =========================
                stats_df = pd.DataFrame({
                    "Metric": metrics,
                    selected_col: make_stats(input_series)
                })

                for col in output_cols:
                    stats_df[col] = make_stats(df_out[col])

                # =========================
                # ADD SUMMARY ROW (SAFE WAY)
                # =========================
                summary_row = pd.DataFrame([{
                    "Metric": "CV (Coefficient of Variation)",
                    selected_col: input_series.std() / (input_series.mean() + 1e-6),
                    **{
                        col: df_out[col].std() / (df_out[col].mean() + 1e-6)
                        for col in output_cols
                    }
                }])
                stats_df = pd.concat([stats_df, summary_row], ignore_index=True)
                st.dataframe(stats_df, use_container_width=True, hide_index=True, height=424)
            else:
                st.info("Run the conditioning pipeline to view statistical comparison.")

        # =========================================================
        # 7. PREVIEW COMPARISON (UPGRADED VISUAL STYLE - CODE CONTROLLED)
        # =========================================================
        with sub1:
            st.subheader("👀 Preview Comparison (Interactive)")
            df_out = st.session_state.get("df_clean_preview")
            if df_out is None or not isinstance(df_out, pd.DataFrame) or df_out.empty:
                st.info("Run conditioning pipeline first to enable preview comparison.")
            else:

                # =========================
                # OUTPUT CURVE SELECTION
                # =========================
                created_cols = [
                    c for c in df_out.columns
                    if c.startswith(custom_prefix)
                ]

                if len(created_cols) == 0:
                    numeric_cols = df_out.select_dtypes(include="number").columns.tolist()
                    created_cols = [c for c in numeric_cols if c != "DEPTH"]

                selected_output = st.selectbox(
                    "Select Processed Curve",
                    created_cols,
                    index=0
                )

                set_meta("conditioning_active_output", selected_output)
                depth = st.session_state.get("active_depth", df_raw["DEPTH"]).values
                raw_source_curve = selected_col

                if "_" in selected_output:
                    candidate = selected_output.split("_")[1]
                    if candidate in df_raw.columns:
                        raw_source_curve = candidate

                # final safety check
                if raw_source_curve not in df_raw.columns:
                    raw_source_curve = selected_col

                raw_curve = np.interp(
                    depth,
                    df_raw["DEPTH"].values,
                    df_raw[raw_source_curve].values
                )

                # processed curve (unchanged logic)
                proc_curve = np.interp(
                    depth,
                    df_out["DEPTH"].values if "DEPTH" in df_out.columns else np.arange(len(df_out)),
                    df_out[selected_output].values
                )

                raw_label = raw_source_curve
                processed_label = selected_output

                fig = go.Figure()

                # RAW
                fig.add_trace(go.Scatter(
                    x=raw_curve,
                    y=depth,
                    mode="lines",
                    name=f"Raw - {raw_label}",
                    line=dict(color="gray", width=1.2),
                    hovertemplate=(
                        "Depth: %{y:.2f} m<br>"
                        "Raw: %{x:.3f}"
                        "<extra></extra>"
                    )
                ))

                # PROCESSED
                fig.add_trace(go.Scatter(
                    x=proc_curve,
                    y=depth,
                    mode="lines",
                    name=f"Processed - {processed_label}",
                    line=dict(color="#00E5FF", width=2),
                    hovertemplate=(
                        "Depth: %{y:.2f} m<br>"
                        "Value: %{x:.3f}"
                        "<extra></extra>"
                    )
                ))

                fig.update_layout(
                    template="plotly_dark",
                    title="Well Log Curve Comparison (Interactive)",
                    xaxis_title=raw_label,
                    yaxis_title="Depth (m)",
                    height=800,
                    hovermode="y unified"
                )

                fig.update_yaxes(autorange="reversed")
                st.plotly_chart(fig, use_container_width=True)