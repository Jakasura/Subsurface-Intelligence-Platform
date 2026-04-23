import os
import numpy as np
import pandas as pd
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
        f"FRM_QC_{date_str}_{time_str}.log"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n📝 FRM QC LOG SAVED: {file_path}")
    return file_path


# ==========================================================
# MAIN DEBUG
# ==========================================================
def debug_frm_calc(
    df,
    generated_cols,
    vp,
    vs,
    rho,
    phi=None,
    debug_dict=None,
    name="FRM_CALC_QC"
):

    log_lines.clear()

    log("\n" + "=" * 70)
    log(f"🪨 {name}")
    log("=" * 70)

    # ======================================================
    # RUN METADATA  (NEW)
    # ======================================================
    if debug_dict:
        log("\n⚙️ RUN METADATA")

        unit_info = debug_dict.get("unit_info", {})
        input_curves = unit_info.get("input_curves", {})
        selected_units = unit_info.get("selected_units", {})

        log("vp curve:", input_curves.get("vp_curve"))
        log("vs curve:", input_curves.get("vs_curve"))
        log("rho curve:", input_curves.get("rho_curve"))
        log("phi curve:", input_curves.get("phi_curve"))
        log("units:", selected_units)

    # ======================================================
    # BASIC INFO
    # ======================================================
    log("\n📊 BASIC INFO")
    log("n_rows:", len(df))
    log("generated_cols:", generated_cols)

    # ======================================================
    # INPUT QC
    # ======================================================
    log("\n🧪 INPUT QC")

    def stat(s):
        s = pd.to_numeric(s, errors="coerce")
        return {
            "mean": float(s.mean()) if not s.isna().all() else None,
            "min": float(s.min()) if not s.isna().all() else None,
            "max": float(s.max()) if not s.isna().all() else None,
            "n_null": int(s.isna().sum()),
        }

    log("vp stats:", stat(vp))
    log("vs stats:", stat(vs))
    log("rho stats:", stat(rho))

    if phi is not None:
        log("phi stats:", stat(phi))

    # overlap fraction
    if debug_dict:
        log(
            "input overlap fraction:",
            debug_dict.get("input_overlap_fraction")
        )

        log(
            "input null fractions:",
            debug_dict.get("input_curve_nulls")
        )

    # ======================================================
    # RANGE QC
    # ======================================================
    log("\n🧪 RANGE QC")

    log(
        "vp range ok:",
        1500 < np.nanmean(vp) < 6500
    )

    log(
        "vs range ok:",
        500 < np.nanmean(vs) < 4000
    )

    log(
        "rho range ok:",
        1.5 < np.nanmean(rho) < 3.0
    )

    # ======================================================
    # OUTPUT NULL FRACTION
    # ======================================================
    log("\n🧪 NULL FRACTION")

    for c in generated_cols:
        log(
            c,
            round(df[c].isna().mean(), 3)
        )

    # ======================================================
    # STATS SUMMARY
    # ======================================================
    log("\n🧪 OUTPUT STATS")

    for c in generated_cols:

        s = pd.to_numeric(df[c], errors="coerce")

        if s.notna().any():
            log(
                c,
                "mean/min/max",
                round(s.mean(), 3),
                round(s.min(), 3),
                round(s.max(), 3)
            )

    # ======================================================
    # PHYSICS CHECK
    # ======================================================
    log("\n🧪 PHYSICS CHECK")

    phys = {}

    if debug_dict:
        phys = debug_dict.get("physics_check", {})

    for k, v in phys.items():
        log(k, v)

    # additional physics
    if "VPVS" in df:
        log(
            "vpvs mean:",
            np.nanmean(df["VPVS"])
        )

    if "AI_WATER" in df and "AI_GAS" in df:
        log(
            "AI drop gas:",
            np.nanmean(df["AI_GAS"])
            <
            np.nanmean(df["AI_WATER"])
        )

    if "BULK_MOD_WATER" in df and "BULK_MOD_GAS" in df:
        log(
            "bulk softening gas:",
            np.nanmean(df["BULK_MOD_GAS"])
            <
            np.nanmean(df["BULK_MOD_WATER"])
        )

    # ======================================================
    # RANGE CHECK (FROM SUBTAB)
    # ======================================================
    if debug_dict:
        log("\n🧪 RANGE CHECK DETAIL")

        for k, v in debug_dict.get("range_check", {}).items():
            log(k, v)

    # ======================================================
    # UNIT QC (FULL DETAIL)
    # ======================================================
    if debug_dict:

        unit_info = debug_dict.get("unit_info")

        if unit_info:

            log("\n🧪 UNIT QC")

            # ----------------------
            # input curve names
            # ----------------------
            log("\ninput curves:")

            for k, v in unit_info.get(
                "input_curves",
                {}
            ).items():

                log(
                    f"{k}:",
                    v
                )

            # ----------------------
            # user selected units
            # ----------------------
            log("\nselected units:")

            for k, v in unit_info.get(
                "selected_units",
                {}
            ).items():

                log(
                    f"{k}:",
                    v
                )

            # ----------------------
            # standardized units
            # ----------------------
            log("\nstandard units:")

            for k, v in unit_info.get(
                "standard_units_after_conversion",
                {}
            ).items():

                log(
                    f"{k}:",
                    v
                )

            # ----------------------
            # value stats
            # ----------------------
            log("\nvalue stats after conversion:")

            for k, v in unit_info.get(
                "value_stats_after_conversion",
                {}
            ).items():

                log(
                    f"{k}:",
                    v
                )

            # ----------------------
            # output units
            # ----------------------
            log("\noutput units:")

            for k, v in unit_info.get(
                "output_units",
                {}
            ).items():

                log(
                    f"{k}:",
                    v
                )

    # ======================================================
    # ADVANCED SETTINGS QC
    # ======================================================
    if debug_dict:
        adv = debug_dict.get("advanced_settings")
        if adv:
            log("\n🧪 ADVANCED SETTINGS")
            for k, v in adv.items():
                log(k, v)

    # ======================================================
    # SENSITIVITY CHECK (NEW)
    # ======================================================
    log("\n🧪 SENSITIVITY CHECK")

    if "AI_DIFF_GAS_WATER" in df:
        log(
            "AI diff gas-water mean:",
            np.nanmean(df["AI_DIFF_GAS_WATER"])
        )

    if "VP_DIFF_GAS_WATER" in df:
        log(
            "VP diff gas-water mean:",
            np.nanmean(df["VP_DIFF_GAS_WATER"])
        )

    # ======================================================
    # WARNINGS
    # ======================================================
    log("\n⚠️ WARNINGS")

    overlap = None

    if debug_dict:
        overlap = debug_dict.get("input_overlap_fraction")

    if overlap is not None and overlap < 0.3:
        log("LOW VP-VS-RHO OVERLAP")

    if len(generated_cols) == 0:
        log("NO OUTPUT GENERATED")

    # ======================================================
    # SAVE FILE
    # ======================================================
    log_dir = r"D:\Dashboard Project\Subsurface Intelligence Platform - FRM - State Manager\log\Rock Physics\Calc FRM"

    qc_text = "\n".join(log_lines)

    write_qc_log(qc_text, log_dir)

    log("\n✅ FRM QC COMPLETE")

    return {
        "n_rows": len(df),
        "n_generated_cols": len(generated_cols)
    }