import streamlit as st
import pandas as pd
import numpy as np
import uuid
from sklearn.preprocessing import StandardScaler
from utils.state_manager import get_masked_df, merge_df, set_result, get_result, get_grouped_curve_options, get_unit_flexible, set_unit

unique_key = str(uuid.uuid4())[:8]
# ======================================
# Uncertainty Estimation dengan Run button
# ======================================
def Uncertainty_Estimation(df, n_simulations=1000, confidence=0.95, prefix="uncertainty"):
    st.markdown("### 🔹 Uncertainty Estimation")

    master_df = get_masked_df()
    numeric_cols = master_df.select_dtypes(include="number").columns.tolist()
    options = get_grouped_curve_options()

    if not numeric_cols:
        st.warning("No numeric columns available.")
        return master_df

    # 🔥 LOAD UI STATE
    ui = get_result("frm", f"{prefix}_ui", {})

    selected_col = st.selectbox(
        "Select numeric column",
        options,
        index=numeric_cols.index(ui.get("col")) if ui.get("col") in numeric_cols else 0
    )

    run_clicked = st.button("Run Uncertainty Estimation")

    # SAVE UI
    set_result("frm", f"{prefix}_ui", {"col": selected_col})

    if run_clicked:
        data = master_df[selected_col].dropna().values

        if len(data) < 2:
            st.warning("Not enough data.")
            return master_df

        sim_means = np.array([
            np.mean(np.random.choice(data, size=len(data), replace=True))
            for _ in range(n_simulations)
        ])

        mean_val = np.mean(sim_means)
        lower_ci = np.percentile(sim_means, (1-confidence)/2*100)
        upper_ci = np.percentile(sim_means, (1+confidence)/2*100)

        st.write(f"Mean: {mean_val:.4f}")
        st.write(f"CI: [{lower_ci:.4f}, {upper_ci:.4f}]")

        st.bar_chart(pd.DataFrame(sim_means, columns=["Simulated Means"]))
        st.line_chart(master_df[selected_col])

        out_df = pd.DataFrame({
            f"{selected_col}_mean": [mean_val]*len(master_df),
            f"{selected_col}_lower": [lower_ci]*len(master_df),
            f"{selected_col}_upper": [upper_ci]*len(master_df),
        })

        merge_df(out_df, source="frm_uncertainty", overwrite=True)
        # ambil unit dari original curve
        base_unit = get_unit_flexible(selected_col)

        set_unit(f"{selected_col}_mean", base_unit)
        set_unit(f"{selected_col}_lower", base_unit)
        set_unit(f"{selected_col}_upper", base_unit)
        st.success("Uncertainty metrics added")

    return get_masked_df()
    
# ======================================
# Trend / Regional Correlation dengan Run
# ======================================
def Trend_Regional_Correlation(df, prefix="trend"):
    st.markdown("### 🔹 Trend / Regional Correlation")
    options = get_grouped_curve_options()
    master_df = get_masked_df()

    if master_df is None or master_df.empty:
        st.warning("No data available.")
        return master_df

    # =========================
    # NUMERIC VALIDATION
    # =========================
    numeric_cols = master_df.select_dtypes(include="number").columns.tolist()

    if len(numeric_cols) < 2:
        st.warning("Need at least 2 numeric columns.")
        return master_df

    # =========================
    # SAFE UI STATE
    # =========================
    ui = get_result("frm", f"{prefix}_ui", {}) or {}

    default_x = ui.get("x")
    default_y = ui.get("y")

    # fallback safe index
    def safe_index(val):
        return numeric_cols.index(val) if val in numeric_cols else 0

    # =========================
    # UI
    # =========================
    curve_x = st.selectbox(
        "X variable",
        ["None"] + options,
        index=(["None"] + numeric_cols).index(ui.get("x", "None") if ui.get("x") in numeric_cols else "None")
    )

    curve_y = st.selectbox(
        "Y variable",
        ["None"] + options,
        index=(["None"] + numeric_cols).index(ui.get("y", "None") if ui.get("y") in numeric_cols else "None")
    )

    run_clicked = st.button("Run Trend Analysis")

    # =========================
    # SAVE UI STATE
    # =========================
    set_result("frm", f"{prefix}_ui", {
        "x": curve_x,
        "y": curve_y
    })

    # =========================
    # RUN LOGIC
    # =========================
    if run_clicked:

        if curve_x == curve_y:
            st.warning("X and Y cannot be the same.")
            return master_df

        df_clean = master_df[[curve_x, curve_y]].dropna()

        if df_clean.shape[0] < 3:
            st.warning("Not enough valid data after removing NaN.")
            return master_df

        if df_clean[curve_x].std() == 0 or df_clean[curve_y].std() == 0:
            st.warning("Constant column detected → correlation not meaningful.")
            return master_df

        corr_val = df_clean[curve_x].corr(df_clean[curve_y])

        st.metric("Correlation", f"{corr_val:.4f}")

        st.scatter_chart(df_clean.head(500))

        # =========================
        # SAFE COLUMN NAMING
        # =========================
        col_name = f"corr_{curve_x}_vs_{curve_y}"

        out_df = pd.DataFrame({
            col_name: [corr_val] * len(master_df)
        })

        merge_df(out_df, source="frm_trend", overwrite=True)
        set_unit(col_name, "unitless")

        st.success(f"Correlation added → {col_name}")

    return get_masked_df()


def render_ml_preview(df, selected_numeric, prefix):

    df_display = df.loc[:, ~df.columns.duplicated()].copy()

    input_cols = [c for c in selected_numeric if c in df_display.columns]

    # 🔥 hanya ambil ML dari modul ini
    ml_cols = [c for c in df_display.columns if c.startswith(prefix)]

    display_cols = list(dict.fromkeys(input_cols + ml_cols))

    if not display_cols:
        st.info("No ML columns to display.")
        return

    st.markdown("### 🤖 ML Preview")

    st.dataframe(
        df_display[display_cols],
        use_container_width=True
    )
    
# ======================================
# ML-ready Features dengan tombol Run
# ======================================
def ML_Features(df, prefix="ML_FRM_"):
    st.markdown("### 🔹 ML-ready Features")

    master_df = get_masked_df()
    options = get_grouped_curve_options()
    numeric_cols = master_df.select_dtypes(include="number").columns.tolist()
    categorical_cols = master_df.select_dtypes(include="object").columns.tolist()
    ui = get_result("frm", f"{prefix}_ui", {})

    raw_default = ui.get("numeric", options[:5])
    default_clean = [c for c in raw_default if c in options]

    selected_numeric = st.multiselect(
        "Select numeric features",
        options,
        default=default_clean
    )

    run_clicked = st.button("Run ML Feature Preparation")

    # SAVE UI
    set_result("frm", f"{prefix}_ui", {"numeric": selected_numeric})

    if run_clicked:
        df_out = master_df.copy()

        # =========================
        # SCALE
        # =========================
        if selected_numeric:
            scaler = StandardScaler()
            df_out[selected_numeric] = scaler.fit_transform(df_out[selected_numeric])

        # =========================
        # REMOVE OLD ENCODED COLS
        # =========================
        encoded_prefix = tuple(categorical_cols)

        cols_to_drop = [
            c for c in df_out.columns
            if any(c.startswith(cat + "_") for cat in categorical_cols)
        ]

        df_out = df_out.drop(columns=cols_to_drop, errors="ignore")

        # =========================
        # ENCODE
        # =========================
        if categorical_cols:
            df_encoded = pd.get_dummies(
                df_out[categorical_cols],
                drop_first=True,
                prefix=[f"ML_FRM_{c}" for c in categorical_cols]
            )
            df_out = pd.concat([df_out, df_encoded], axis=1)

        # =========================
        # REMOVE DUPLICATE COLS (FINAL GUARD)
        # =========================
        df_out = df_out.loc[:, ~df_out.columns.duplicated()]

        # =========================
        # SAVE
        # =========================
        new_cols = [c for c in df_out.columns if c not in master_df.columns]

        merge_df(df_out[new_cols], source="frm_ml", overwrite=True)
        # =========================
        # NUMERIC (scaled)
        # =========================
        for col in selected_numeric:
            if col in master_df.columns:
                set_unit(col, "z-score")  # overwrite jadi scaled

        # =========================
        # ENCODED
        # =========================
        for col in df_out.columns:
            if col.startswith("ML_FRM_"):
                set_unit(col, "binary")

        st.success("ML features generated")

        # 🔥 tampilkan sample saja (biar ringan)
        render_ml_preview(df_out, selected_numeric, prefix="ML_FRM_")

    return get_masked_df()
    