import streamlit as st
from utils.render_cards import render_cards

def process_log_permeability(
    df_log,
    perm_cols,
    perm_col,
    method,
    use_interval,
    depth_range,
    unit_map,
    normalize_fn,
    render_cards,
    st
):
    """
    Improved permeability processing with proper unit handling (mD standard)
    """

    def to_range(value):
        return (value, value)

    if df_log is None or df_log.empty:
        st.warning("No log data available")
        return None

    if not perm_cols:
        st.warning("No permeability curve found (K*, PERM, etc)")
        return None

    df_work = df_log.copy()

    # =========================
    # DEPTH FILTER
    # =========================
    if use_interval and depth_range and "DEPTH" in df_work.columns:
        dmin, dmax = depth_range
        df_work = df_work[
            (df_work["DEPTH"] >= dmin) &
            (df_work["DEPTH"] <= dmax)
        ].copy()

    perm_series = df_work[perm_col].dropna()

    if perm_series.empty:
        st.warning("Selected permeability data is empty")
        return None

    # =========================
    # UNIT DETECTION
    # =========================
    unit = str(unit_map.get(perm_col, "unknown")).lower().replace(" ", "")

    raw_series = perm_series.copy()

    # =========================
    # UNIT CONVERSION (NOT NORMALIZATION)
    # =========================
    perm_series = normalize_fn(perm_series, unit)

    # =========================
    # QC FLAGS (PHYSICS-BASED)
    # =========================
    raw_max = raw_series.max()
    norm_max = perm_series.max()
    norm_min = perm_series.min()

    # realistic permeability checks
    very_high_perm = norm_max > 10000   # >10 Darcy
    ultra_low_perm = norm_min < 0.0001  # nano range
    negative_flag = (perm_series < 0).any()

    qc_flag = "OK"
    if very_high_perm or ultra_low_perm or negative_flag:
        qc_flag = "⚠️ ISSUE"

    # =========================
    # STATS
    # =========================
    mean_val = perm_series.mean()
    median_val = perm_series.median()
    p10 = perm_series.quantile(0.10)
    p50 = median_val
    p90 = perm_series.quantile(0.90)

    # =========================
    # BUILD OVERRIDE
    # =========================
    perm_override = {}

    if method == "Mean":
        perm_override["permeability"] = to_range(mean_val)

    elif method == "P50":
        perm_override["permeability"] = to_range(p50)

    elif method == "P10-P90 Range":
        perm_override["permeability"] = (p10, p90)

    # =========================
    # DEBUG UI
    # =========================
    with st.expander("🧪 Permeability Debug Panel", expanded=True):

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            render_cards({"Unit": unit})

        with c2:
            render_cards({"Raw Max": f"{raw_max:.3f}"})

        with c3:
            render_cards({"Final Max (mD)": f"{norm_max:.3f}"})

        with c4:
            render_cards({"QC Flag": qc_flag})

        if qc_flag != "OK":
            st.subheader("QC Interpretation")

            if very_high_perm:
                st.warning("Very high permeability detected (>10 Darcy equivalent)")

            if ultra_low_perm:
                st.warning("Ultra-low permeability detected (<0.0001 mD)")

            if negative_flag:
                st.warning("Negative permeability detected (invalid data)")

        st.subheader("Statistics (mD)")

        colA, colB = st.columns(2)

        with colA:
            st.write("#### Raw Data")
            st.write(f"Mean: {raw_series.mean():.4f}")
            st.write(f"P50: {raw_series.median():.4f}")
            st.write(f"P10: {raw_series.quantile(0.10):.4f}")
            st.write(f"P90: {raw_series.quantile(0.90):.4f}")

        with colB:
            st.write("#### Converted Data (mD)")
            st.write(f"Mean: {mean_val:.4f}")
            st.write(f"P50: {p50:.4f}")
            st.write(f"P10: {p10:.4f}")
            st.write(f"P90: {p90:.4f}")

    # =========================
    # OUTPUT MESSAGE
    # =========================
    if method == "Mean":
        st.success(f"Mean Permeability ({perm_col}) [mD]: {mean_val:.4f}")

    elif method == "P50":
        st.success(f"P50 Permeability ({perm_col}) [mD]: {median_val:.4f}")

    elif method == "P10-P90 Range":
        st.success(f"{perm_col} → P10: {p10:.4f} | P90: {p90:.4f} (mD)")

    return perm_override