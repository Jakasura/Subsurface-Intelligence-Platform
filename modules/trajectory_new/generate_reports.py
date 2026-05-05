import pandas as pd
import numpy as np
from .qaqc_engine import run_qaqc_checks
from .pad_map_utils import build_global_slot_coordinates

# ======================================================
# REPORT GENERATOR - TRAJECTORY
# ======================================================
def generate_trajectory_report(trajectories):

    if not trajectories:
        return {}

    summary_rows = []
    metric_rows = []

    for name, df in trajectories:

        df = df.copy()

        # 🔥 FORCE NUMERIC (CRITICAL FIX)
        for c in ["x", "y", "md", "tvd", "inclination", "dls"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")

        total_md = df["md"].max() if "md" in df.columns else None
        final_tvd = df["tvd"].iloc[-1] if "tvd" in df.columns else None

        # 🔥 SAFE DISPLACEMENT
        displacement = None
        if {"x", "y"}.issubset(df.columns):
            displacement = np.sqrt(df["x"]**2 + df["y"]**2).max()

        max_inc = df["inclination"].max() if "inclination" in df.columns else None
        max_dls = df["dls"].max() if "dls" in df.columns else None

        summary_rows.append({
            "Well": name,
            "Total MD": round(total_md, 2) if pd.notnull(total_md) else None,
            "Final TVD": round(final_tvd, 2) if pd.notnull(final_tvd) else None,
            "Max Displacement": round(displacement, 2) if displacement is not None else None,
            "Max Inclination": round(max_inc, 2) if pd.notnull(max_inc) else None,
            "Max DLS": round(max_dls, 2) if pd.notnull(max_dls) else None,
            "Stations": len(df)
        })

        metric_rows.append({
            "Well": name,
            "Metric": "Trajectory Quality",
            "Value": "OK" if (max_dls is not None and max_dls < 8) else "REVIEW"
        })

    return {
        "summary": pd.DataFrame(summary_rows),
        "metrics": pd.DataFrame(metric_rows)
    }

# ======================================================
# REPORT GENERATOR - SURVEY CALC
# ======================================================
def generate_survey_report(df, method, well_name):
    """
    df = calculated survey result
    """

    if df is None or len(df) == 0:
        return {}

    # -------------------------
    # METRICS
    # -------------------------
    final_x = df["x"].iloc[-1]
    final_y = df["y"].iloc[-1]
    final_tvd = df["tvd"].iloc[-1]
    total_md = df["md"].max()

    max_inc = df["inclination"].max() if "inclination" in df.columns else None
    final_azi = df["azimuth"].iloc[-1] if "azimuth" in df.columns else None

    # -------------------------
    # QUALITY CHECKS
    # -------------------------
    md_diff_issue = (df["md"].diff().dropna() <= 0).any()

    quality = "OK"
    if md_diff_issue:
        quality = "WARNING"

    # -------------------------
    # SUMMARY TABLE
    # -------------------------
    summary = {
        "Well": well_name,
        "Method": method,
        "Final X (Easting)": round(final_x, 2),
        "Final Y (Northing)": round(final_y, 2),
        "Final TVD": round(final_tvd, 2),
        "Total MD": round(total_md, 2),
        "Max Inclination": round(max_inc, 2) if max_inc is not None else None,
        "Final Azimuth": round(final_azi, 2) if final_azi is not None else None,
        "Quality": quality
    }

    # -------------------------
    # METRICS DETAIL
    # -------------------------
    metrics = pd.DataFrame([
        {"Metric": "MD Monotonicity", "Status": "FAIL" if md_diff_issue else "PASS"},
        {"Metric": "Method Used", "Status": method},
        {"Metric": "Trajectory Completeness", "Status": "OK"}
    ])

    return {
        "summary": pd.DataFrame([summary]),
        "metrics": metrics
    }

# ======================================================
# REPORT GENERATOR - QAQC
# ======================================================
def generate_qaqc_report(traj_dict, thresholds):

    if traj_dict is None:
        return {}

    summary_rows = []
    issue_rows = []
    detail_rows = []

    for well, df in traj_dict.items():

        issues, flagged = run_qaqc_checks(
            df,
            thresholds.get("azi", 45),
            thresholds.get("inc", 10),
            thresholds.get("gap", 3)
        )

        critical = sum(1 for i in issues if i["severity"] == "Critical")
        warning = sum(1 for i in issues if i["severity"] == "Warning")

        score = max(100 - (critical * 25 + warning * 10), 0)

        summary_rows.append({
            "Well": well,
            "Health Score": score,
            "Critical": critical,
            "Warnings": warning,
            "Flagged Rows": len(flagged),
            "QAQC Status": (
                "PASS"
                if critical == 0 and warning == 0
                else "REVIEW"
            )
        })

        for i in issues:
            issue_rows.append({
                "Well": well,
                "Severity": i["severity"],
                "Issue": i["issue"]
            })

        for row in flagged:
            row_copy = row.copy()
            row_copy["Well"] = well
            detail_rows.append(row_copy)

    summary_df = pd.DataFrame(summary_rows)

    metrics_dict = {
        "Portfolio Wells": len(summary_df),
        "Avg Health Score": round(summary_df["Health Score"].mean(), 2),
        "Total Critical": int(summary_df["Critical"].sum()),
        "Total Warnings": int(summary_df["Warnings"].sum()),
        "Total Flagged Rows": int(summary_df["Flagged Rows"].sum())
    }

    return {
        "summary": summary_df,
        "metrics": metrics_dict,
        "issues": pd.DataFrame(issue_rows),
        "details": pd.DataFrame(detail_rows)
    }

# ======================================================
# REPORT GENERATOR - ANTI-COLLISION
# ======================================================
def generate_anti_collision_report(result_df):
    if result_df is None or result_df.empty:
        return {}

    return {
        "summary": result_df,
        "metrics": {
            "Total Pairs": len(result_df),
            "Critical": int((result_df["Risk"] == "CRITICAL").sum()),
            "High": int((result_df["Risk"] == "HIGH").sum()),
            "Min Distance": float(result_df["Closest Distance"].min())
        },
        "details": result_df.copy()
    }

# ======================================================
# REPORT GENERATOR - TARGET WINDOW
# ======================================================
def generate_target_window_report(summary_rows):

    if not summary_rows:
        return {}

    df = pd.DataFrame(summary_rows)

    df["Compliance Status"] = np.where(
        df["In-Zone %"] >= 80,
        "EXCELLENT",
        np.where(
            df["In-Zone %"] >= 60,
            "GOOD",
            "POOR"
        )
    )

    metrics_dict = {
        "Portfolio Wells": len(df),
        "Avg In-Zone %": round(df["In-Zone %"].mean(), 2),
        "Best Well": df.loc[df["In-Zone %"].idxmax(), "Well"],
        "Worst Well": df.loc[df["In-Zone %"].idxmin(), "Well"],
        "Avg Zone Length": round(df["Zone Length"].mean(), 2),
        "Excellent Wells": int((df["Compliance Status"] == "EXCELLENT").sum())
    }

    issues_rows = []

    for _, row in df.iterrows():

        if row["In-Zone %"] < 60:
            issues_rows.append({
                "Well": row["Well"],
                "Severity": "Critical",
                "Issue": f"Poor target exposure ({row['In-Zone %']}%)"
            })

        elif row["In-Zone %"] < 80:
            issues_rows.append({
                "Well": row["Well"],
                "Severity": "Warning",
                "Issue": f"Moderate target exposure ({row['In-Zone %']}%)"
            })

    return {
        "summary": df,
        "metrics": metrics_dict,
        "issues": pd.DataFrame(issues_rows),
        "details": df.copy()
    }

# ======================================================
# UPGRADED REPORT GENERATOR - COMPLETION
# ======================================================
def generate_completion_report(completion_results):

    if not completion_results:
        return {}

    summary_rows = []
    issues_rows = []
    details_rows = []

    for well, data in completion_results.items():

        metrics = data["metrics"]

        summary_rows.append({
            "Well": well,
            "Survey Max MD": metrics["Survey Max MD"],
            "Build Length": metrics["Build Length"],
            "Lateral Length": metrics["Lateral Length"],
            "Frac Stages": metrics["Frac Stages"],
            "Total Clusters": metrics["Total Clusters"],
            "Toe Validated": metrics["Toe Validated"],
            "Completion Readiness": (
                "READY"
                if len(data.get("issues", [])) == 0
                else "REVIEW"
            )
        })

        details_rows.append({
            "Well": well,
            "Kickoff": data.get("kickoff"),
            "Casing Shoe": data.get("casing"),
            "Landing": data.get("landing"),
            "Toe": data.get("toe"),
            "Stage Length": data.get("stage_length"),
            "Clusters / Stage": data.get("clusters_per_stage")
        })

        for issue in data.get("issues", []):
            issues_rows.append({
                "Well": well,
                "Severity": "Warning",
                "Issue": issue
            })

    summary_df = pd.DataFrame(summary_rows)

    metrics_dict = {
        "Total Wells": len(summary_df),
        "Avg Build Length": round(summary_df["Build Length"].mean(), 2),
        "Avg Lateral Length": round(summary_df["Lateral Length"].mean(), 2),
        "Total Frac Stages": int(summary_df["Frac Stages"].sum()),
        "Total Clusters": int(summary_df["Total Clusters"].sum()),
        "Ready Wells": int((summary_df["Completion Readiness"] == "READY").sum())
    }

    return {
        "summary": summary_df,
        "metrics": metrics_dict,
        "issues": pd.DataFrame(issues_rows),
        "details": pd.DataFrame(details_rows)
    }

# ======================================================
# REPORT GENERATOR - PAD MAP
# ======================================================
def build_pad_map_report(
    df_slots,
    well_df,
    pad_issues,
    slot_spacing_issues,
    slot_duplicate_issues,
    cross_pad_issues,
    well_issues,
    trajectory_issues
):
    # =====================================================
    # SAFE DATASETS
    # =====================================================
    df_slots = df_slots.copy() if df_slots is not None else pd.DataFrame()
    well_df = well_df.copy() if well_df is not None else pd.DataFrame()

    pad_issues = pd.DataFrame(pad_issues) if pad_issues is not None else pd.DataFrame()
    slot_spacing_issues = pd.DataFrame(slot_spacing_issues) if slot_spacing_issues is not None else pd.DataFrame()
    slot_duplicate_issues = pd.DataFrame(slot_duplicate_issues) if slot_duplicate_issues is not None else pd.DataFrame()
    cross_pad_issues = pd.DataFrame(cross_pad_issues) if cross_pad_issues is not None else pd.DataFrame()
    well_issues = pd.DataFrame(well_issues) if well_issues is not None else pd.DataFrame()
    trajectory_issues = pd.DataFrame(trajectory_issues) if trajectory_issues is not None else pd.DataFrame()

    # =====================================================
    # SAFE COLUMN DETECTION
    # =====================================================
    pad_col = None
    for c in ["Pad Name", "Pad"]:
        if c in df_slots.columns:
            pad_col = c
            break

    slot_col = None
    for c in ["Slot", "Slot Name", "Well Slot"]:
        if c in df_slots.columns:
            slot_col = c
            break

    well_col = None
    for c in ["Well", "Well Name"]:
        if c in well_df.columns:
            well_col = c
            break

    # =====================================================
    # CORE COUNTS
    # =====================================================
    total_pads = (
        int(df_slots[pad_col].dropna().astype(str).nunique())
        if pad_col is not None and not df_slots.empty
        else 0
    )

    total_slots = len(df_slots)

    total_wells = (
        int(well_df[well_col].dropna().astype(str).nunique())
        if well_col is not None and not well_df.empty
        else 0
    )

    linked_trajectories = (
        int(well_df["Trajectory"].dropna().astype(str).nunique())
        if "Trajectory" in well_df.columns and not well_df.empty
        else 0
    )

    # =====================================================
    # LAYOUT DIMENSIONS
    # =====================================================
    global_slots = build_global_slot_coordinates(df_slots)

    layout_width = (
        float(global_slots["Global X"].max() - global_slots["Global X"].min())
        if "Global X" in global_slots.columns and not global_slots.empty
        else 0.0
    )

    layout_length = (
        float(global_slots["Global Y"].max() - global_slots["Global Y"].min())
        if "Global Y" in global_slots.columns and not global_slots.empty
        else 0.0
    )

    # =====================================================
    # ISSUE COUNTS
    # =====================================================
    issue_counts = {
        "Pad Issues": len(pad_issues),
        "Slot Spacing Issues": len(slot_spacing_issues),
        "Slot Duplicate Issues": len(slot_duplicate_issues),
        "Cross Pad Issues": len(cross_pad_issues),
        "Well Issues": len(well_issues),
        "Trajectory Issues": len(trajectory_issues)
    }

    total_issues = sum(issue_counts.values())

    # =====================================================
    # SEVERITY SCORE
    # =====================================================
    critical_issues = (
        len(cross_pad_issues)
        + len(well_issues)
        + len(trajectory_issues)
    )

    warning_issues = (
        len(slot_spacing_issues)
        + len(slot_duplicate_issues)
        + len(pad_issues)
    )

    if critical_issues == 0 and warning_issues == 0:
        qaqc_status = "PASS"
        health_score = 100

    else:
        penalty = (
            critical_issues * 10
            + warning_issues * 3
        )

        health_score = max(0, 100 - penalty)

        if health_score >= 85:
            qaqc_status = "GOOD"
        elif health_score >= 70:
            qaqc_status = "WARNING"
        else:
            qaqc_status = "CRITICAL"

    # =====================================================
    # PAD BREAKDOWN
    # =====================================================
    if pad_col is not None and not df_slots.empty:

        pad_summary = (
            df_slots.groupby(pad_col)
            .agg(
                Total_Slots=(slot_col if slot_col else pad_col, "count"),
                Min_X=("Offset X", "min") if "Offset X" in df_slots.columns else (pad_col, "count"),
                Max_X=("Offset X", "max") if "Offset X" in df_slots.columns else (pad_col, "count"),
                Min_Y=("Offset Y", "min") if "Offset Y" in df_slots.columns else (pad_col, "count"),
                Max_Y=("Offset Y", "max") if "Offset Y" in df_slots.columns else (pad_col, "count")
            )
            .reset_index()
        )

        if "Min_X" in pad_summary.columns and "Max_X" in pad_summary.columns:
            pad_summary["Pad Width"] = pad_summary["Max_X"] - pad_summary["Min_X"]

        if "Min_Y" in pad_summary.columns and "Max_Y" in pad_summary.columns:
            pad_summary["Pad Length"] = pad_summary["Max_Y"] - pad_summary["Min_Y"]

    else:
        pad_summary = pd.DataFrame()

    # =====================================================
    # CONSOLIDATED ISSUE TABLE
    # =====================================================
    def tag_issue(df, category):
        if df.empty:
            return df
        temp = df.copy()
        temp["Issue Category"] = category
        return temp

    all_issues = pd.concat(
        [
            tag_issue(pad_issues, "PAD"),
            tag_issue(slot_spacing_issues, "SLOT_SPACING"),
            tag_issue(slot_duplicate_issues, "SLOT_DUPLICATE"),
            tag_issue(cross_pad_issues, "CROSS_PAD"),
            tag_issue(well_issues, "WELL"),
            tag_issue(trajectory_issues, "TRAJECTORY")
        ],
        ignore_index=True
    )

    # =====================================================
    # EXECUTIVE METRICS
    # =====================================================
    metrics = {
        "QAQC Status": qaqc_status,
        "Health Score": health_score,
        "Total Pads": total_pads,
        "Total Slots": total_slots,
        "Total Wells": total_wells,
        "Linked Trajectories": linked_trajectories,
        "Layout Width": layout_width,
        "Layout Length": layout_length,
        "Critical Issues": critical_issues,
        "Warnings": warning_issues,
        "Total Issues": total_issues
    }

    # =====================================================
    # RETURN PACKAGE
    # =====================================================
    return {
        "summary": df_slots,
        "well_details": well_df,
        "pad_summary": pad_summary,
        "metrics": metrics,
        "issue_counts": issue_counts,
        "issues": all_issues,
        "pad_issues": pad_issues,
        "slot_spacing_issues": slot_spacing_issues,
        "slot_duplicate_issues": slot_duplicate_issues,
        "cross_pad_issues": cross_pad_issues,
        "well_issues": well_issues,
        "trajectory_issues": trajectory_issues
    }

# ======================================================
# REPORT GENERATOR - ANALYTICS
# ======================================================
def build_analytics_report(selected_well, analytics_type, df, result=None):
    """
    Standard report generator for analytics tab
    """

    summary = {
        "Well": selected_well,
        "Analysis Type": analytics_type,
        "Rows": len(df),
    }

    metrics = {}

    # ============================
    # DLS
    # ============================
    if analytics_type == "DLS Distribution" and "dls" in df.columns:

        metrics = {
            "Max DLS": float(df["dls"].max()),
            "Avg DLS": float(df["dls"].mean()),
            "P90 DLS": float(df["dls"].quantile(0.9)),
            "Std DLS": float(df["dls"].std()),
        }

    # ============================
    # BUILD RATE
    # ============================
    elif analytics_type == "Build Rate" and result is not None:

        metrics = {
            "Max Build": float(result.max()),
            "Avg Build": float(result.mean()),
            "Median Build": float(result.median()),
        }

    # ============================
    # TURN RATE
    # ============================
    elif analytics_type == "Turn Rate" and result is not None:

        metrics = {
            "Max Turn": float(result.max()),
            "Avg Turn": float(result.mean()),
            "Median Turn": float(result.median()),
        }

    # ============================
    # TORTUOSITY
    # ============================
    elif analytics_type == "Tortuosity" and result is not None:

        metrics = {
            "Tortuosity Index": float(result),
            "Classification": (
                "Excellent" if result < 1.05
                else "Moderate" if result < 1.15
                else "High"
            )
        }

    # ============================
    # DISPLACEMENT
    # ============================
    elif analytics_type == "Displacement Efficiency" and result is not None:

        metrics = {
            "Efficiency %": float(result),
        }

    # ============================
    # SMOOTHNESS
    # ============================
    elif analytics_type == "Survey Smoothness" and result is not None:

        metrics = {
            "DLS Std": float(result),
        }

    return {
        "summary": pd.DataFrame([summary]),
        "metrics": metrics,
        "details": df
    }