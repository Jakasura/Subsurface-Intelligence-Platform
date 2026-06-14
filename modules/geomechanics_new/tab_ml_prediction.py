import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from utils.state_manager import get_masked_df, add_column, set_result, get_result, get_grouped_curve_options_geomech
from sklearn.ensemble import RandomForestRegressor

from .debug.debug_geomech_ml_prediction import debug_geomech_ml_prediction

# ======================================================
# OPTIONAL ML
# ======================================================
try:
    from sklearn.ensemble import RandomForestRegressor
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

# ==================================================
# ML PREDICTION
# ==================================================
def render_ml_prediction():
    st.subheader("🧠 ML-Based Property Prediction")
    st.caption("Each input log produces its own ML-derived curve + heatmap")
    df = get_masked_df()  # ✅ FIX
    if df is None or df.empty:
        st.warning("Geomechanics dataset is empty.")
        return

    if not SKLEARN_AVAILABLE:
        st.warning("scikit-learn not installed")
        return

    # ---------------------------
    # USER INPUT
    # ---------------------------
    df = get_masked_df()  # 🔥 selalu ambil terbaru
    options, valid_columns = get_grouped_curve_options_geomech()

    target = st.selectbox(
        "Target Property",
        ["UCS_MPa", "Young_GPa"],  # 🔥 FIX nama column
        key="geomech_ml_target"
    )

    features = st.multiselect(
        "Input Logs (2 or more)",
        options,
        default=[c for c in ["RHOB", "DT"] if c in df.columns],
        key="geomech_ml_features"
    )

    if len(features) < 2:
        st.warning("Select at least 2 input logs")
        return

    if target not in df.columns:
        st.info("Run Rock Properties first to generate target")
        return

    # ---------------------------
    # RUN ML
    # ---------------------------
    if st.button("Run ML Prediction"):

        clean = df[features + [target]].dropna()
        if len(clean) < 50:
            st.warning("Not enough clean data (<50 samples)")
            return

        X = clean[features]
        y = clean[target]

        model = RandomForestRegressor(
            n_estimators=300,
            max_depth=12,
            random_state=42
        )
        model.fit(X, y)

        baseline = model.predict(df[features])

        debug_geomech_ml_prediction(
            df=df,
            features=features,
            target=target,
            model=model,
            baseline=baseline,
            X=df[features]
        )

        # ---------------------------
        # PER-LOG CONTRIBUTION
        # ---------------------------
        for feat in features:
            X_mod = df[features].copy()
            X_mod[feat] = X_mod[feat].mean()

            contrib = baseline - model.predict(X_mod)

            col_name = f"{target}_ML_from_{feat}"

            # 🔥 IMPORTANT: overwrite, bukan duplicate
            add_column(col_name, contrib, source="geomechanics", overwrite=True)

        # 🔥 simpan metadata
        set_result("geomechanics", "ml", {
            "target": target,
            "features": features
        })

        st.success("ML prediction & per-log curves generated ✅")

    # ==================================================
    # 🔥 RENDER (OUTSIDE BUTTON → PERSISTENT)
    # ==================================================
    ml_res = get_result("geomechanics", "ml")

    if not ml_res:
        st.info("Run ML Prediction first")
        return

    df = get_masked_df()  # 🔥 refresh lagi

    target = ml_res["target"]
    features = ml_res["features"]

    # ==================================================
    # PLOT 1 — ML CURVES
    # ==================================================
    fig = go.Figure()

    plotted = False

    for feat in features:
        col_name = f"{target}_ML_from_{feat}"

        if col_name in df.columns:
            fig.add_trace(go.Scatter(
                x=df[col_name],
                y=df.index,
                name=f"ML from {feat}"
            ))
            plotted = True

    if plotted:
        fig.update_layout(
            title=f"{target} – ML Prediction per Input Log",
            yaxis=dict(autorange="reversed", title="Depth"),
            xaxis=dict(title=target),
            height=600
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("ML columns not found — rerun ML")

    # ==================================================
    # PLOT 2 — HEATMAP
    # ==================================================
    heatmap_data = {}

    for feat in features:
        if feat not in df.columns:
            continue

        X_perm = df[features].copy()
        X_perm[feat] = np.random.permutation(X_perm[feat].values)

        # fallback kalau model tidak ada
        try:
            perm_pred = model.predict(X_perm)
            heatmap_data[feat] = np.abs(baseline - perm_pred)
        except:
            continue

    if heatmap_data:
        heat_df = pd.DataFrame(heatmap_data, index=df.index)
        heat_df = heat_df.div(heat_df.sum(axis=1), axis=0)

        fig_hm = go.Figure(
            data=go.Heatmap(
                z=heat_df.T.values,
                x=heat_df.index,
                y=heat_df.columns,
                colorscale="Viridis",
                colorbar=dict(title="Relative Importance")
            )
        )

        fig_hm.update_layout(
            title="ML Relative Log Importance vs Depth",
            xaxis_title="Depth",
            yaxis_title="Input Log",
            height=400 + 30 * len(features)
        )

        st.plotly_chart(fig_hm, use_container_width=True)