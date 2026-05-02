import pandas as pd

# ======================================================
# QAQC ENGINE
# ======================================================
def run_qaqc_checks(
    df,
    azi_threshold=45,
    inc_threshold=10,
    gap_multiplier=3
):

    issues = []
    flagged_rows = []

    # --------------------------------------------------
    # REQUIRED
    # --------------------------------------------------
    if "md" not in df.columns:
        issues.append({
            "severity": "Critical",
            "issue": "Missing required column: md"
        })
        return issues, flagged_rows

    # --------------------------------------------------
    # MD MONOTONIC
    # --------------------------------------------------
    md_diff = df["md"].diff()

    bad_rows = df.index[md_diff <= 0].tolist()

    if bad_rows:
        issues.append({
            "severity": "Critical",
            "issue": f"Non-monotonic MD at rows: {bad_rows}"
        })

        for r in bad_rows:
            flagged_rows.append({
                "row": r,
                "type": "Non-monotonic MD"
            })

    # --------------------------------------------------
    # DUPLICATE MD
    # --------------------------------------------------
    dup_rows = df.index[df["md"].duplicated()].tolist()

    if dup_rows:
        issues.append({
            "severity": "Warning",
            "issue": f"Duplicate MD stations: {len(dup_rows)}"
        })

        for r in dup_rows:
            flagged_rows.append({
                "row": r,
                "type": "Duplicate MD"
            })

    # --------------------------------------------------
    # LARGE GAPS
    # --------------------------------------------------
    valid_diff = md_diff.dropna()

    if len(valid_diff) > 0:

        threshold = valid_diff.median() * gap_multiplier

        gap_rows = df.index[md_diff > threshold].tolist()

        if gap_rows:
            issues.append({
                "severity": "Warning",
                "issue": f"Large MD gaps > {round(threshold,2)}"
            })

            for r in gap_rows:
                flagged_rows.append({
                    "row": r,
                    "type": "Large MD Gap"
                })

    # --------------------------------------------------
    # AZI SPIKES
    # --------------------------------------------------
    if "azimuth" in df.columns:

        azi_jump = df["azimuth"].diff().abs()

        spike_rows = df.index[azi_jump > azi_threshold].tolist()

        if spike_rows:
            issues.append({
                "severity": "Warning",
                "issue": f"Azimuth spikes > {azi_threshold}°"
            })

            for r in spike_rows:
                flagged_rows.append({
                    "row": r,
                    "type": "Azimuth Spike"
                })

    # --------------------------------------------------
    # INC SPIKES
    # --------------------------------------------------
    if "inclination" in df.columns:

        inc_jump = df["inclination"].diff().abs()

        spike_rows = df.index[inc_jump > inc_threshold].tolist()

        if spike_rows:
            issues.append({
                "severity": "Warning",
                "issue": f"Inclination spikes > {inc_threshold}°"
            })

            for r in spike_rows:
                flagged_rows.append({
                    "row": r,
                    "type": "Inclination Spike"
                })

    return issues, flagged_rows