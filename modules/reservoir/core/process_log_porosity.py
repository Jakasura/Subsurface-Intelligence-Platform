import streamlit as st
from utils.render_cards import render_cards

def process_log_porosity(
    df_log,
    phi_cols,
    phi_col,
    method,
    use_interval,
    depth_range,
    unit_map,
    normalize_fn,
    render_cards,
    st
):
    """
    FULL DROP-IN replacement untuk blok porosity UI kamu
    """

    def to_range(value):
        return (value, value)

    if df_log is None or df_log.empty:
        st.warning("No log data available")
        return None

    if not phi_cols:
        st.warning("No porosity curve found (PHI*, NPHI, POR, etc)")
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

    phi_series = df_work[phi_col].dropna()

    if phi_series.empty:
        st.warning("Selected porosity data is empty")
        return None

    # =========================
    # UNIT DETECTION
    # =========================
    unit = str(unit_map.get(phi_col, "unknown")).lower().replace(" ", "")

    # =========================
    # RAW COPY
    # =========================
    raw_series = phi_series.copy()

    # =========================
    # NORMALIZATION (YOUR ORIGINAL FUNCTION)
    # =========================
    phi_series = normalize_fn(phi_series, unit)

    # =========================
    # QC FLAGS (UNCHANGED LOGIC)
    # =========================
    raw_max = raw_series.max()
    norm_max = phi_series.max()

    is_percent_like = raw_max > 1.5
    extreme_outlier = norm_max > 1.2
    suspected_issue = is_percent_like and norm_max <= 0.5

    # =========================
    # STATS
    # =========================
    mean_val = phi_series.mean()
    median_val = phi_series.median()
    p10 = phi_series.quantile(0.10)
    p50 = median_val
    p90 = phi_series.quantile(0.90)

    # =========================
    # BUILD OVERRIDE
    # =========================
    phi_override = {}

    if method == "Mean":
        phi_override["porosity"] = to_range(mean_val)

    elif method == "P50":
        phi_override["porosity"] = to_range(p50)

    elif method == "P10-P90 Range":
        phi_override["porosity"] = (p10, p90)

    # =========================
    # DEBUG UI (NO LOSS)
    # =========================
    with st.expander("🧪 Porosity Debug Panel", expanded=True):

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            render_cards({"Unit": unit})

        with c2:
            render_cards({"Raw Max": f"{raw_max:.3f}"})

        with c3:
            render_cards({"Norm Max": f"{norm_max:.3f}"})

        with c4:
            render_cards({
                "QC Flag": "⚠️ ISSUE" if (suspected_issue or extreme_outlier) else "OK"
            })

        if suspected_issue or extreme_outlier:
            st.subheader("QC Interpretation")

            if suspected_issue:
                st.warning("Possible unit mismatch: % vs fraction conversion detected")

            if extreme_outlier:
                st.warning("Normalized porosity exceeds physical limit (>1.0)")

        st.subheader("Statistics Comparison")

        colA, colB = st.columns(2)

        with colA:
            st.write("#### Raw Data")
            st.write(f"Mean: {raw_series.mean():.4f}")
            st.write(f"P50: {raw_series.median():.4f}")
            st.write(f"P10: {raw_series.quantile(0.10):.4f}")
            st.write(f"P90: {raw_series.quantile(0.90):.4f}")

        with colB:
            st.write("#### Normalized Data (fraction)")
            st.write(f"Mean: {mean_val:.4f}")
            st.write(f"P50: {p50:.4f}")
            st.write(f"P10: {p10:.4f}")
            st.write(f"P90: {p90:.4f}")

    # =========================
    # OUTPUT MESSAGE (UNCHANGED)
    # =========================
    if method == "Mean":
        st.success(f"Mean Porosity ({phi_col}): {mean_val:.4f}")

    elif method == "P50":
        st.success(f"P50 Porosity ({phi_col}): {median_val:.4f}")

    elif method == "P10-P90 Range":
        st.success(f"{phi_col} → P10: {p10:.4f} | P90: {p90:.4f}")

    return phi_override