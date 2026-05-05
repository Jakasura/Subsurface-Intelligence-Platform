import random
import os
import numpy as np

SEED = 42
np.random.seed(SEED)
random.seed(SEED)
os.environ["PYTHONHASHSEED"] = str(SEED)

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
import matplotlib.pyplot as plt
import shap
from plotly.subplots import make_subplots
from sklearn.base import clone
from ..interpolation_transformer import InterpolationTransformer

from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.metrics import (
    r2_score, mean_squared_error,
    accuracy_score, confusion_matrix,
    roc_curve, auc, classification_report
)
from sklearn.preprocessing import LabelEncoder

# Regression
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.svm import SVR
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from sklearn.neural_network import MLPRegressor

# Classification
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from xgboost import XGBClassifier
from sklearn.utils.multiclass import type_of_target

# Clustering
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.decomposition import PCA
from scipy.cluster.hierarchy import dendrogram, linkage

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_regression, f_classif

from ..debug.debug_ml_tab import debug_ml_tab
from modules.log_display.renderers.curve_renderer import generate_log_ticks_fixed
from ..ml_unit_registry import ML_UNIT_REGISTRY
from sklearn.model_selection import TimeSeriesSplit

from ..ml_unit_handler import (
    normalize_ml_curve
)

from utils.state_manager import (
    get_df,
    add_column,
    set_result,
    get_grouped_curve_options,
    merge_df,
)

MAX_PAIRPLOT_ROWS = 1000
MAX_SHAP_SAMPLES = 2000
RANDOM_STATE = 42

def interpolate_features(df, features, max_gap, max_consecutive_nan=10):
    df_copy = df.copy()
    for col in features:
        if col not in df_copy.columns:
            continue

        series = pd.to_numeric(df_copy[col], errors="coerce")
        nan_groups = (
            series.isna()
            .astype(int)
            .groupby(series.notna().astype(int).cumsum())
            .cumsum()
        )

        interpolated = series.interpolate(limit=max_gap, limit_direction="forward")
        interpolated[nan_groups > max_consecutive_nan] = np.nan
        df_copy[col] = interpolated
    return df_copy

def build_pipeline(model, task_type, n_features, prediction_mode="Strict Overlap Only", max_gap=10):
    if task_type == "Regression":
        selector_score = f_regression
    else:
        selector_score = f_classif

    valid_k = min(n_features, max(3, int(np.sqrt(n_features))))
    selector = SelectKBest(score_func=selector_score, k=valid_k)
    steps = []

    if prediction_mode in ["Smart Gap Fill (Interpolated Features)", "Hybrid Zone-Based Prediction"]:
        steps.append(("interpolate", InterpolationTransformer(max_gap=max_gap)))

    steps.extend([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("selector", selector),
        ("model", model)
    ])

    pipeline = Pipeline(steps)
    return pipeline

def detect_depth_column(df):
    depth_candidates = [
        "DEPTH", "DEPT", "MD", "TVD", "Depth", "depth",
        "Measured Depth", "Measured_Depth"
    ]
    for col in depth_candidates:
        if col in df.columns:
            return col
    return None

def prepare_depth_index(df):
    df = df.copy()
    df = df.loc[:, ~df.columns.duplicated()].copy()
    depth_col = detect_depth_column(df)

    if depth_col:
        df[depth_col] = pd.to_numeric(df[depth_col], errors="coerce")
        df = df.dropna(subset=[depth_col])
        df = df[(df[depth_col] > -1000) & (df[depth_col] < 100000)]
        df = df.set_index(depth_col)

    else:
        df.index = pd.to_numeric(
            df.index,
            errors="coerce"
        )
        df = df[~df.index.isna()]
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="first")]
    return df

def safe_train_test_split(X, y, task_type, test_size=0.3, random_state=SEED):
    if len(X) < 20:
        raise ValueError("Dataset too small for ML training")

    stratify = None
    if task_type == "Classification":
        unique_counts = pd.Series(y).value_counts()
        if unique_counts.min() >= 2:
            stratify = y

    return train_test_split(X, y, test_size=test_size, random_state=random_state, stratify=stratify)

def get_param_grid(model_type):
    grids = {
        "Random Forest": {"model__n_estimators": [100, 300], "model__max_depth": [None, 10, 20]},
        "XGBoost": {"model__n_estimators": [100, 300], "model__learning_rate": [0.03, 0.1], "model__max_depth": [3, 6]},
        "LightGBM": {"model__n_estimators": [100, 300], "model__learning_rate": [0.03, 0.1]},
        "Support Vector Regression": {"model__C": [0.1, 1, 10], "model__gamma": ["scale", "auto"]},
        "Support Vector Machine": {"model__C": [0.1, 1, 10]},
        "k-Nearest Neighbors": {"model__n_neighbors": [3, 5, 7]}
    }

    return grids.get(model_type, {})

def get_model(task_type, model_type):
    regression_models = {
        "Linear Regression": LinearRegression(),
        "Ridge Regression": Ridge(alpha=1.0),
        "Lasso Regression": Lasso(alpha=0.001, selection="random", random_state=SEED, max_iter=5000),
        "Decision Tree": DecisionTreeRegressor(max_depth=12, min_samples_leaf=5, random_state=SEED),
        "Random Forest": RandomForestRegressor(n_estimators=300, max_depth=20, min_samples_leaf=3, n_jobs=-1, random_state=SEED),
        "XGBoost": XGBRegressor(n_estimators=300, learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.8, random_state=SEED, verbosity=0),
        "LightGBM": LGBMRegressor(n_estimators=300, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, random_state=SEED, verbose=-1),
        "Support Vector Regression": SVR(C=1.0, gamma="scale"),
        "Artificial Neural Network": MLPRegressor(hidden_layer_sizes=(128, 64), learning_rate_init=0.001, early_stopping=True, max_iter=1000, random_state=SEED)
    }
    classification_models = {
        "Logistic Regression": LogisticRegression(max_iter=3000, class_weight="balanced", random_state=SEED),
        "Random Forest": RandomForestClassifier(n_estimators=300, max_depth=20, class_weight="balanced", n_jobs=-1, random_state=SEED),
        "XGBoost": XGBClassifier(eval_metric="logloss", n_estimators=300, learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.8, random_state=SEED, verbosity=0),
        "Support Vector Machine": SVC(probability=True, class_weight="balanced", random_state=SEED),
        "k-Nearest Neighbors": KNeighborsClassifier(n_neighbors=5)
    }
    clustering_models = {
        "K-Means": KMeans(n_clusters=4, random_state=SEED, n_init="auto"),
        "DBSCAN": DBSCAN(eps=0.5, min_samples=10),
        "Hierarchical Clustering": AgglomerativeClustering(n_clusters=4)
    }
    if task_type == "Regression":
        return regression_models[model_type]
    elif task_type == "Classification":
        return classification_models[model_type]
    return clustering_models[model_type]

def detect_curve_family(curve_name):
    c = str(curve_name).upper().strip()
    for family, cfg in ML_UNIT_REGISTRY.items():
        for alias in cfg["aliases"]:
            if alias in c:
                return family
    return None

def validate_ml_features(df, features):
    valid_features = []
    for feature in features:
        if feature not in df.columns:
            continue
        series = pd.to_numeric(df[feature], errors="coerce")
        valid_count = series.notna().sum()

        if valid_count < 20:
            continue
        if series.nunique() <= 1:
            continue
        valid_features.append(feature)

    return valid_features

def render_ml_unit_selector(features, target=None):
    unit_map = {}
    valid_features = [f for f in features if str(f).strip() != ""]

    feature_rendered = False
    for curve in valid_features:
        family = detect_curve_family(curve)
        if family is None:
            continue

        registry = ML_UNIT_REGISTRY[family]
        unit_options = list(registry["units"].keys())
        default_unit = registry["standard_unit"]
        if not feature_rendered:
            st.markdown("#### Feature Units")
            feature_rendered = True

        default_index = unit_options.index(default_unit)
        unit = st.selectbox(
            f"{curve} Unit",
            unit_options,
            index=default_index,
            key=f"ml_unit_{curve}"
        )
        unit_map[curve] = unit

    if target:
        family = detect_curve_family(target)
        if family:
            registry = ML_UNIT_REGISTRY[family]
            unit_options = list(registry["units"].keys())
            default_unit = registry["standard_unit"]
            st.subheader("Target Unit")
            unit = st.selectbox(
                f"{target} Unit",
                unit_options,
                index=unit_options.index(default_unit),
                key=f"ml_target_unit_{target}"
            )
            unit_map[target] = unit

    return unit_map

def build_prediction_dataset(df, features, mode, max_gap=None, min_feature_fraction=0.7):
    valid_features = [f for f in features if f in df.columns]

    if len(valid_features) == 0:
        return pd.DataFrame()

    df_pred = df[valid_features].copy()
    if mode == "Strict Overlap Only":
        return df_pred.dropna()

    # FEATURE AVAILABLE
    elif mode == "Feature Available Only":
        valid_mask = (
            df_pred.notna().mean(axis=1)
            >= min_feature_fraction
        )
        return df_pred[valid_mask]

    # SMART GAP FILL
    elif mode == "Smart Gap Fill (Interpolated Features)":
        df_pred = interpolate_features(
            df_pred,
            valid_features,
            max_gap
        )
        return df_pred.dropna()

    # HYBRID
    elif mode == "Hybrid Zone-Based Prediction":

        df_pred = interpolate_features(
            df_pred,
            valid_features,
            max_gap
        )
        valid_mask = (df_pred.notna().mean(axis=1) >= min_feature_fraction)
        return df_pred[valid_mask]
    return pd.DataFrame()

def build_training_dataset(df, features, target, mode, max_gap=None, apply_interpolation=True):
    valid_features = [
        f for f in features
        if f is not None and f in df.columns
    ]

    valid_target = (target is not None and target in df.columns)
    cols = valid_features.copy()

    if valid_target:
        cols.append(target)

    cols = list(dict.fromkeys(cols))

    if len(cols) == 0:
        return pd.DataFrame()

    if mode == "Strict Overlap Only":
        df_train = df[cols].copy()
        df_train = df_train.dropna()
        return df_train

    elif mode == "Feature Available Only":
        df_train = df[cols].copy()
        if valid_target:
            df_train = df_train.dropna(
                subset=[target]
            )
        if len(valid_features) > 0:
            df_train = df_train.dropna(
                subset=valid_features
            )
        return df_train

    elif mode == "Smart Gap Fill (Interpolated Features)":
        df_train = df[cols].copy()
        if len(valid_features) > 0:
            if apply_interpolation:
                df_train = interpolate_features(
                    df_train,
                    valid_features,
                    max_gap
                )
        if valid_target:
            df_train = df_train.dropna(subset=[target])
        if len(valid_features) > 0:
            df_train = df_train.dropna(subset=valid_features)

        return df_train

    elif mode == "Hybrid Zone-Based Prediction":
        df_train = df[cols].copy()
        if len(valid_features) > 0:
            if apply_interpolation:
                df_train = interpolate_features(
                    df_train,
                    valid_features,
                    max_gap
                )

        if len(valid_features) > 0:
            valid_mask = (
                df_train[valid_features]
                .notna()
                .mean(axis=1) >= 0.7
            )
            df_train = df_train[valid_mask]

        if valid_target:
            df_train = df_train.dropna(subset=[target])
        if len(valid_features) > 0:
            df_train = df_train.dropna(subset=valid_features)

        return df_train
    return pd.DataFrame()

def render_ml_tab():
    st.subheader("Petrophysics Machine Learning Suite")
    df = get_df()

    if df is None or df.empty or df.shape[1] == 0:
        st.warning("Dataset Empty / Not Available.")
        st.stop()

    df = prepare_depth_index(df)
    for col in df.select_dtypes(include=[np.float64]).columns:
        df[col] = df[col].astype(np.float32)
    df = df.loc[:, ~df.columns.duplicated()].copy()
    num_cols = df.select_dtypes(include=[np.number]).columns
    if len(num_cols) > 0:
        df[num_cols] = df[num_cols].replace(-999.25, np.nan)

    if df.empty:
        st.warning("No data available.")
        return

    df = df.loc[:, ~df.columns.duplicated()].copy()
    options = get_grouped_curve_options()

    task_type = st.selectbox(
        "Select ML Task",
        ["Regression", "Classification", "Clustering"],
        key="ml_task"
    )

    MODEL_OPTIONS = {
        "Regression": [
            "Linear Regression", "Ridge Regression", "Lasso Regression",
            "Decision Tree", "Random Forest", "XGBoost", "LightGBM",
            "Support Vector Regression",
            "Artificial Neural Network"
        ],
        "Classification": [
            "Logistic Regression", "Random Forest", "XGBoost",
            "Support Vector Machine", "k-Nearest Neighbors"
        ],
        "Clustering": [
            "K-Means", "DBSCAN", "Hierarchical Clustering"
        ]
    }

    model_type = st.selectbox("Select Model", MODEL_OPTIONS[task_type], key="ml_model")
    CATEGORY_HEADERS = [opt for opt in options if str(opt).startswith("---")]
    target = None
    if task_type != "Clustering":
        target = st.selectbox(
            "Select Target Curve:",
            options,
            key="ml_target"
        )

        # Prevent category header selection
        if target in CATEGORY_HEADERS:
            st.warning("Please select a valid curve, not a category header.")
            target = None

    features_raw = st.multiselect("Select Feature Curves:", options, key="ml_features")

    # Remove category headers
    invalid_features = [f for f in features_raw if f in CATEGORY_HEADERS]
    if invalid_features:
        st.warning("Please select valid curves only, not category headers.")

    features = [f for f in features_raw if f not in CATEGORY_HEADERS]
    unit_map = render_ml_unit_selector(features=features, target=target)
    run_shap = st.checkbox("Enable SHAP Explainability", value=False, key="run_shap")
    
    # DEPTH FILTER
    st.markdown("### Depth Interval Filter")
    depth_min_global = float(df.index.min())
    depth_max_global = float(df.index.max())

    min_depth = st.number_input(
        "Min Depth",
        min_value=depth_min_global,
        max_value=depth_max_global,
        value=depth_min_global,
        step=1.0
    )

    max_depth = st.number_input(
        "Max Depth",
        min_value=depth_min_global,
        max_value=depth_max_global,
        value=depth_max_global,
        step=1.0
    )

    if min_depth >= max_depth:
        st.error("Min Depth must be less than Max Depth.")
        st.stop()
    df = df.loc[min_depth:max_depth]

    st.subheader("Prediction Coverage Mode")
    prediction_mode = st.radio(
        "Prediction Coverage Mode",
        [
            "Strict Overlap Only",
            "Feature Available Only",
            "Smart Gap Fill (Interpolated Features)",
            "Hybrid Zone-Based Prediction"
        ],
        index=0,
        horizontal=True,
        label_visibility="collapsed",
    )

    with st.expander("Prediction Coverage Mode Help", expanded=False):

        st.markdown("""
    ### Prediction Coverage Mode Guide

    Controls how the ML engine handles missing curves (NaN gaps) during training and prediction.

    ---

    ### 🔹 Strict Overlap Only

    **Best for**
    - Clean benchmarking
    - High-confidence model evaluation
    - Scientific validation

    **Behavior**
    - Uses ONLY depth intervals where ALL selected features AND target exist
    - Any row containing missing values is removed
    - Produces the cleanest dataset

    **Pros**
    - ✅ Highest data consistency
    - ✅ Best statistical reliability
    - ✅ Lowest risk of noisy predictions

    **Cons**
    - ❌ Can drastically reduce usable samples
    - ❌ Large depth gaps may be excluded

    **Recommended for**
    - Model comparison
    - Research workflows
    - Validation studies

    ---

    ### 🔹 Feature Available Only

    **Best for**
    - Full-well prediction
    - Real operational workflows
    - Sparse datasets

    **Behavior**
    - Training still uses valid overlap
    - Prediction runs wherever enough feature curves exist
    - Missing features are tolerated based on coverage threshold

    **Pros**
    - ✅ Preserves larger prediction interval
    - ✅ More practical for real wells
    - ✅ Handles incomplete logs better

    **Cons**
    - ❌ Prediction confidence varies by depth
    - ❌ May introduce unstable zones

    **Recommended for**
    - Field deployment
    - Incomplete logging suites
    - Production workflows

    ---

    ### 🔹 Smart Gap Fill (Interpolated Features)

    **Best for**
    - Small logging gaps
    - Smooth continuous curves
    - Moderate missing data

    **Behavior**
    - Automatically interpolates short missing gaps
    - Uses nearby samples to reconstruct features
    - Controlled by Maximum Interpolation Gap

    **Pros**
    - ✅ Significantly increases usable samples
    - ✅ Maintains continuous predictions
    - ✅ Works well for smooth petrophysical logs

    **Cons**
    - ❌ Interpolation may introduce artificial patterns
    - ❌ Large gaps remain unreliable

    **Recommended for**
    - GR, RHOB, NPHI, DT interpolation
    - Conventional petrophysical datasets

    **Tip**
    - Keep interpolation gap conservative (5–15 samples)

    ---

    ### 🔹 Hybrid Zone-Based Prediction

    **Best for**
    - Advanced real-world datasets
    - Highly heterogeneous wells
    - Maximizing prediction coverage

    **Behavior**
    - Combines interpolation + feature availability logic
    - Predicts dynamically depending on local feature quality
    - Allows partial feature coverage

    **Pros**
    - ✅ Maximum prediction coverage
    - ✅ Robust against irregular logging gaps
    - ✅ Flexible across complex wells

    **Cons**
    - ❌ Highest uncertainty in sparse intervals
    - ❌ Requires careful QC interpretation

    **Recommended for**
    - Multi-well regional datasets
    - Operational AI workflows
    - Sparse or mixed-quality logs

    ---

    ### 📌 General Recommendation

    If unsure:

    - Start with:
    **Strict Overlap Only**

    - For real field prediction:
    **Feature Available Only**

    - For wells with moderate gaps:
    **Smart Gap Fill**

    - For maximum coverage:
    **Hybrid Zone-Based Prediction**
    """)

    max_gap = None
    min_feature_fraction = 0.7

    if prediction_mode in ["Smart Gap Fill (Interpolated Features)", "Hybrid Zone-Based Prediction"]:
        max_gap = st.slider("Maximum interpolation gap", min_value=1, max_value=50, value=10)

    if prediction_mode in ["Feature Available Only", "Hybrid Zone-Based Prediction"]:
        min_feature_fraction = st.slider("Minimum feature coverage fraction", min_value=0.1, max_value=1.0, value=0.7, step=0.05)

    if prediction_mode in [
        "Smart Gap Fill (Interpolated Features)",
        "Hybrid Zone-Based Prediction"
    ]:

        X_train = interpolate_features(X_train, features, max_gap=max_gap)
        X_test = interpolate_features(X_test, features, max_gap=max_gap)

        # drop rows still containing NaN
        train_mask = X_train.notna().all(axis=1)
        test_mask = X_test.notna().all(axis=1)

        X_train = X_train[train_mask]
        y_train = y_train.loc[X_train.index]

        X_test = X_test[test_mask]
        y_test = y_test.loc[X_test.index]

    valid_features = [f for f in features if f in df.columns]
    if len(valid_features) != len(features):
        st.warning("Some selected features are invalid and were ignored.")

    features = validate_ml_features(df, valid_features)
    if task_type != "Clustering":
        if target is not None and target not in df.columns:
            st.warning("Selected target is invalid.")
            target = None

    with st.expander("Coverage Preview"):
        coverage_df = pd.DataFrame(index=df.index)
        for col in features:
            if col in df.columns:
                coverage_df[col] = ~df[col].isna()

        if task_type != "Clustering" and target:
            coverage_df[target] = ~df[target].isna()

        coverage_summary = pd.DataFrame({
            "Curve": coverage_df.columns,
            "Available Samples": coverage_df.sum().values,
            "Coverage %": (
                coverage_df.sum().values / len(df) * 100
            ).round(2)
        })

        st.dataframe(coverage_summary, use_container_width=True, hide_index=True)
        strict_mask = coverage_df.all(axis=1)
        feature_only_mask = coverage_df[features].all(axis=1)
        smart_fill_df = df[features].copy().interpolate(limit=max_gap)
        smart_mask = smart_fill_df.notna().all(axis=1)

        st.info(f""" Strict Valid Interval: {strict_mask.sum()} samples ({strict_mask.mean()*100:.2f}% of selected depth) """)
        train_preview_df = build_training_dataset(df, features, target, prediction_mode, max_gap)
        st.warning(f"Training Samples ({prediction_mode}): "f"{len(train_preview_df)} samples")

        df_train = build_training_dataset(df, features, target, prediction_mode, max_gap=max_gap)
        prediction_df = build_prediction_dataset(df, features, prediction_mode, max_gap=max_gap, min_feature_fraction=min_feature_fraction)

        st.info(
            f"""
            Prediction Mode Active:
            {prediction_mode}

            Training Samples:
            {len(df_train)}

            Prediction Samples:
            {len(prediction_df)}
            """
        )
        st.success(f"Feature Only Coverage: {feature_only_mask.sum()} samples")
        st.success(f"Smart Fill Coverage: {smart_mask.sum()} samples")

    # TRAIN
    if st.button("Train Model"):
        try:
            if task_type != "Clustering" and (
                target is None or target not in df.columns
            ):
                st.warning("Please select a valid target curve, not a category header.")
                return

            if any(f not in df.columns for f in features):
                st.warning("Please select valid feature curves only.")
                return

            if len(features) == 0:
                st.warning("Select at least one feature.")
                return

            df_ml_input = df.copy()
            for curve, unit in unit_map.items():
                if curve not in df_ml_input.columns:
                    continue

                df_ml_input[curve] = normalize_ml_curve(
                    df_ml_input[curve],
                    curve_name=curve,
                    from_unit=unit
                )
            st.success("ML unit normalization completed.")

            if task_type != "Clustering":
                if target in features:
                    st.warning("Target cannot be a feature.")
                    return
                df_ml = build_training_dataset(
                    df_ml_input,
                    features,
                    target,
                    prediction_mode,
                    max_gap=max_gap,
                    apply_interpolation=False
                )
                prediction_df = build_prediction_dataset(
                    df_ml_input,
                    features,
                    prediction_mode,
                    max_gap=max_gap,
                    min_feature_fraction=min_feature_fraction
                )

                prediction_df["FeatureCoverage"] = (prediction_df[features].notna().mean(axis=1))
                low_coverage_fraction = (prediction_df["FeatureCoverage"] < 0.5).mean()

                if low_coverage_fraction > 0.2:
                    st.warning(
                        "Large fraction of predictions have low feature coverage."
                    )
                if prediction_df.empty:
                    st.error("No valid feature rows available for prediction.")
                    return
            else:
                df_ml = build_prediction_dataset(
                    df_ml_input,
                    features,
                    prediction_mode,
                    max_gap=max_gap,
                    min_feature_fraction=min_feature_fraction
                )
                prediction_df = build_prediction_dataset(
                    df_ml_input,
                    features,
                    prediction_mode,
                    max_gap=max_gap
                )

                prediction_df["FeatureCoverage"] = (prediction_df[features].notna().mean(axis=1))
                if prediction_df.empty:
                    st.error("No valid feature rows available for prediction.")
                    return

            if df_ml.empty:
                st.error("No valid data after cleaning.")
                return
            X = df_ml[features]

            # REGRESSION
            if task_type == "Regression":
                X = df_ml[features]
                y = df_ml[target]
                model = get_model(task_type, model_type)
                X_train, X_test, y_train, y_test = safe_train_test_split(X, y, task_type=task_type)

                pipeline = build_pipeline(
                    model=model,
                    task_type="Regression",
                    n_features=X.shape[1],
                    prediction_mode=prediction_mode,
                    max_gap=max_gap
                )

                param_grid = get_param_grid(model_type)
                if len(param_grid) > 0:
                    grid = GridSearchCV(
                        pipeline,
                        param_grid,
                        cv=5,
                        scoring="r2",
                        n_jobs=-1
                    )

                    grid.fit(X_train, y_train)
                    model = grid.best_estimator_
                    st.info(f"Best Params: {grid.best_params_}")

                else:
                    model = pipeline
                    model.fit(X_train, y_train)
                    
                y_pred = model.predict(X_test)
                selector = model.named_steps["selector"]
                selected_mask = selector.get_support()
                selected_features = np.array(features)[selected_mask]
                r2 = r2_score(y_test, y_pred)
                rmse = np.sqrt(mean_squared_error(y_test, y_pred))
                st.success("Model trained successfully!")
            
                debug_ml_tab(
                    df=df_ml,
                    features=features,
                    target=target,
                    task_type="Regression",
                    model_name=model_type,
                    X_train=X_train,
                    X_test=X_test,
                    y_train=y_train,
                    y_test=y_test,
                    y_pred=y_pred,
                    model=model
                )

            # Visualization
                # PAIRPLOT
                st.markdown("### Pairplot (Feature Relationships)")
                if len(features) <= 6:  # avoid overload
                    # Theme Config
                    BG_FIG = "#0e1117"
                    BG_AX = "#111827"
                    TEXT = "#e5e7eb"
                    GRID = "#374151"
                    SCATTER = "#60a5fa"
                    KDE = "#38bdf8"
                    TITLE_SIZE = 12
                    LABEL_SIZE = 9
                    TICK_SIZE = 7

                    # Seaborn Theme
                    sns.set_theme(
                        style="dark",
                        rc={
                            "axes.facecolor": BG_AX,
                            "figure.facecolor": BG_FIG,
                            "axes.edgecolor": GRID,
                            "grid.color": GRID,
                            "text.color": TEXT,
                            "axes.labelcolor": TEXT,
                            "xtick.color": TEXT,
                            "ytick.color": TEXT,
                        }
                    )

                    # Pairplot
                    pairplot_df = df_ml.sample(
                        min(len(df_ml), MAX_PAIRPLOT_ROWS),
                        random_state=RANDOM_STATE
                    )
                    g = sns.pairplot(
                        pairplot_df[features + [target]],
                        diag_kind="kde",
                        height=1,
                        aspect=1,
                        plot_kws={
                            "alpha": 0.7,
                            "s": 35,
                            "color": SCATTER,
                            "edgecolor": "none"
                        },
                        diag_kws={
                            "fill": True,
                            "color": KDE,
                            "alpha": 0.7
                        }
                    )

                    # Figure Styling
                    g.fig.patch.set_facecolor(BG_FIG)

                    # spacing antar subplot
                    g.fig.subplots_adjust(top=0.97, wspace=0.08, hspace=0.08)

                    # overall figure size
                    g.fig.set_size_inches(12, 12)
                    for ax_row in g.axes:
                        for ax in ax_row:

                            if ax is None:
                                continue

                            ax.set_facecolor(BG_AX)
                            ax.tick_params(colors=TEXT, labelsize=TICK_SIZE)
                            ax.xaxis.label.set_color(TEXT)
                            ax.yaxis.label.set_color(TEXT)
                            ax.xaxis.label.set_size(LABEL_SIZE)
                            ax.yaxis.label.set_size(LABEL_SIZE)

                            ax.grid(alpha=0.15, linestyle="--")
                            for spine in ax.spines.values():
                                spine.set_color(GRID)

                    # Streamlit Render
                    st.pyplot(g.fig, use_container_width=True)
                    plt.close(g.fig)

                # CORRELATION HEATMAP
                st.markdown("### Feature Correlation Heatmap")
                fig_corr = px.imshow(
                    df_ml[features + [target]].corr(),
                    text_auto=True,
                    color_continuous_scale="RdBu_r"
                )
                fig_corr.update_layout(height=500)
                st.plotly_chart(fig_corr, use_container_width=True)

                # CROSS VALIDATION
                st.markdown("### Cross Validation")
                st.write(f"R²: {r2:.3f}")
                st.write(f"RMSE: {rmse:.3f}")

                if len(param_grid) > 0:
                    cv_scores = np.array([grid.best_score_])
                else:
                    cv_folds = min(5,max(2, len(X_train) // 20))
                    cv_model = clone(model)
                    cv_scores = cross_val_score(
                        cv_model,
                        X_train,
                        y_train,
                        cv=cv_folds,
                        scoring="r2",
                        n_jobs=-1,
                        error_score="raise"
                    )
                st.write("CV R² Scores:", cv_scores)
                if len(param_grid) > 0:
                    st.info("Displayed score is GridSearch best CV score.")
                st.write("Mean CV R²:", cv_scores.mean())

                # RESIDUAL ANALYSIS (PROPER VERSION)
                st.markdown("### Residual Analysis")
                residual_df = pd.DataFrame({
                    "Actual": y_test,
                    "Predicted": y_pred
                }).dropna()

                residual = (
                    residual_df["Actual"] -
                    residual_df["Predicted"]
                )
                fig, axes = plt.subplots(1, 3, figsize=(18, 5))
                fig.patch.set_facecolor("#0e1117")

                # Histogram
                axes[0].set_facecolor("#1e293b")
                sns.histplot(residual, kde=True, ax=axes[0], color="#22d3ee")
                axes[0].set_title("Residual Distribution", color="white")
                axes[0].tick_params(colors="white")

                # Residual vs Predicted
                axes[1].set_facecolor("#1e293b")
                sns.scatterplot(x=residual_df["Predicted"], y=residual, ax=axes[1], color="#f97316")
                axes[1].axhline(0, color="red", linestyle="--")
                axes[1].set_title("Residual vs Predicted", color="white")
                axes[1].tick_params(colors="white")

                # QQ Plot
                from scipy import stats
                axes[2].set_facecolor("#1e293b")
                stats.probplot(residual, dist="norm", plot=axes[2])
                axes[2].set_title("QQ Plot", color="white")
                axes[2].tick_params(colors="white")

                plt.tight_layout()
                st.pyplot(fig, use_container_width=True)
                plt.close(fig)

                # FEATURE IMPORTANCE
                if model_type in ["Random Forest", "XGBoost", "LightGBM", "Decision Tree"]:
                    st.markdown("### Feature Importance")
                    trained_model = model.named_steps["model"]
                    importance_df = pd.DataFrame({
                        "Feature": selected_features,
                        "Importance": trained_model.feature_importances_
                    })

                    fig_imp = px.bar(
                        importance_df,
                        x="Importance",
                        y="Feature",
                        orientation="h"
                    )
                    st.plotly_chart(fig_imp, use_container_width=True)

                # FEATURE IMPORTANCE (RF only)
                if model_type in ["Random Forest", "XGBoost", "LightGBM", "Decision Tree"]:
                    st.markdown("### Feature Importance Heatmap")
                    trained_model = model.named_steps["model"]
                    importance_df = pd.DataFrame({
                        "Feature": selected_features,
                        "Importance": trained_model.feature_importances_
                    })

                    fig_imp = px.imshow(
                        importance_df.set_index("Feature"),
                        text_auto=True,
                        color_continuous_scale="Viridis",
                        aspect="auto"
                    )

                    fig_imp.update_layout(height=400)
                    st.plotly_chart(fig_imp, use_container_width=True)

                # FULL WELL PLOT
                st.markdown("### Logs + Prediction (Multi Track)")
                df_plot = df.copy()

                # remove duplicate cols
                df_plot = df_plot.loc[:, ~df_plot.columns.duplicated()].copy()

                # numeric cleanup
                for col in features + [target]:
                    if col in df_plot.columns:
                        df_plot[col] = pd.to_numeric(df_plot[col], errors="coerce")

                X_predict = prediction_df[features]
                prediction_values = safe_predict(model, X_predict, min_feature_fraction=min_feature_fraction)
                df_plot["Prediction"] = np.nan

                df_plot.loc[
                    prediction_df.index,
                    "Prediction"
                ] = prediction_values

                # Depth cleanup + sorting
                depth = pd.to_numeric(df_plot.index, errors="coerce")
                valid_depth_mask = ~pd.isna(depth)

                df_plot = df_plot.loc[valid_depth_mask]
                depth = depth[valid_depth_mask]

                # Ensure sorted depth
                sort_idx = np.argsort(depth)

                df_plot = df_plot.iloc[sort_idx]
                depth = depth[sort_idx]

                plot_features = features.copy()

                if enable_feature_selection:
                    try:
                        selector = model.named_steps["selector"]
                        selected_mask = selector.get_support()
                        plot_features = list(np.array(features)[selected_mask])
                    except Exception:
                        plot_features = features.copy()

                # AUTO TRACK GROUPING
                gr_curves = []
                density_curves = []
                neutron_curves = []
                resistivity_curves = []
                sonic_curves = []
                other_curves = []

                for curve in plot_features:
                    c = curve.upper()
                    if any(x in c for x in ["GR", "Gamma Ray", "ICGR"]):
                        gr_curves.append(curve)
                    elif any(x in c for x in ["RHOB", "DEN"]):
                        density_curves.append(curve)
                    elif any(x in c for x in ["NPHI", "NEU", "PHI"]):
                        neutron_curves.append(curve)
                    elif any(x in c for x in ["RT", "RES", "ILD", "LLD", "ATRT"]):
                        resistivity_curves.append(curve)
                    elif any(x in c for x in ["DT", "DTC", "DTS", "SONIC", "DTCO", "DTSM"]):
                        sonic_curves.append(curve)
                    else:
                        other_curves.append(curve)

                # TRACK COUNT
                track_titles = []
                if gr_curves:
                    track_titles.append("Gamma Ray")
                if density_curves or neutron_curves:
                    track_titles.append("Density / Neutron")
                if resistivity_curves:
                    track_titles.append("Resistivity")
                if sonic_curves:
                    track_titles.append("Sonic")
                if other_curves:
                    track_titles.append("Other Curves")
                track_titles.append("Prediction")
                n_tracks = len(track_titles)

                # CREATE SUBPLOTS
                fig = make_subplots(
                    rows=1,
                    cols=n_tracks,
                    shared_yaxes=True,
                    horizontal_spacing=0.03,
                    subplot_titles=track_titles
                )
                track_idx = 1

                # TRACK 1 — GR
                if gr_curves:
                    for curve in gr_curves:
                        fig.add_trace(
                            go.Scatter(
                                x=df_plot[curve],
                                y=depth,
                                mode="lines",
                                name=curve,
                                line=dict(width=1.5)
                            ),
                            row=1,
                            col=track_idx
                        )

                    fig.update_xaxes(
                        title_text="GR",
                        row=1,
                        col=track_idx
                    )

                    track_idx += 1

                # TRACK 2 — RHOB + NPHI
                if density_curves or neutron_curves:
                    for curve in density_curves:
                        fig.add_trace(
                            go.Scatter(
                                x=df_plot[curve],
                                y=depth,
                                mode="lines",
                                name=curve,
                                line=dict(width=1.5)
                            ),
                            row=1,
                            col=track_idx
                        )

                    for curve in neutron_curves:
                        fig.add_trace(
                            go.Scatter(
                                x=df_plot[curve],
                                y=depth,
                                mode="lines",
                                name=curve,
                                line=dict(
                                    width=1.5,
                                    dash="dot"
                                )
                            ),
                            row=1,
                            col=track_idx
                        )

                    # neutron-density overlay style
                    fig.update_xaxes(
                        title_text="RHOB / NPHI",
                        row=1,
                        col=track_idx
                    )

                    track_idx += 1

                # TRACK 3 — RESISTIVITY
                if resistivity_curves:
                    major_ticks, minor_ticks = generate_log_ticks_fixed(0.2, 2000)
                    all_ticks = sorted(list(set(major_ticks + minor_ticks)))

                    for curve in resistivity_curves:
                        x_data = pd.to_numeric(df_plot[curve], errors="coerce")
                        x_data = x_data.where(x_data >= 0.2)

                        fig.add_trace(
                            go.Scatter(
                                x=x_data,
                                y=depth,
                                mode="lines",
                                name=curve,
                                line=dict(width=1.5),
                                connectgaps=False
                            ),
                            row=1,
                            col=track_idx
                        )

                    # MAJOR GRID
                    fig.update_xaxes(
                        type="log",
                        range=[
                            np.log10(0.2),
                            np.log10(2000)
                        ],
                        tickmode="array",
                        tickvals=major_ticks,
                        ticktext=[
                            f"{v:g}" for v in major_ticks
                        ],
                        title_text="Resistivity (ohm.m)",
                        showgrid=True,
                        gridwidth=1,
                        ticks="inside",
                        ticklen=8,
                        tickwidth=1,
                        minor=dict(
                            tickmode="array",
                            tickvals=minor_ticks,
                            ticks="inside",
                            ticklen=4,
                            showgrid=True
                        ),
                        row=1,
                        col=track_idx
                    )

                    for tick in minor_ticks:
                        fig.add_vline(
                            x=tick,
                            line_width=0.4,
                            opacity=0.25,
                            row=1,
                            col=track_idx
                        )

                    track_idx += 1

                # TRACK 4 — SONIC
                if sonic_curves:
                    for curve in sonic_curves:
                        fig.add_trace(
                            go.Scatter(
                                x=df_plot[curve],
                                y=depth,
                                mode="lines",
                                name=curve,
                                line=dict(width=1.5)
                            ),
                            row=1,
                            col=track_idx
                        )

                    # sonic normally reversed
                    fig.update_xaxes(
                        autorange="reversed",
                        title_text="Sonic",
                        row=1,
                        col=track_idx
                    )

                    track_idx += 1

                # TRACK 5 — OTHER
                if other_curves:
                    for curve in other_curves:
                        fig.add_trace(
                            go.Scatter(
                                x=df_plot[curve],
                                y=depth,
                                mode="lines",
                                name=curve,
                                line=dict(width=1.2)
                            ),
                            row=1,
                            col=track_idx
                        )

                    fig.update_xaxes(
                        title_text="Other",
                        row=1,
                        col=track_idx
                    )

                    track_idx += 1
                    
                # FINAL TRACK — PREDICTION
                fig.add_trace(
                    go.Scatter(
                        x=df_plot[target],
                        y=depth,
                        mode="lines",
                        name="Actual",
                        line=dict(width=2)
                    ),
                    row=1,
                    col=track_idx
                )

                fig.add_trace(
                    go.Scatter(
                        x=df_plot["Prediction"],
                        y=depth,
                        mode="lines",
                        name="Prediction",
                        line=dict(
                            width=2,
                            dash="dash"
                        )
                    ),
                    row=1,
                    col=track_idx
                )

                fig.update_xaxes(title_text=target, row=1, col=track_idx)

                # GLOBAL LAYOUT
                fig.update_layout(
                    template="plotly_dark",
                    height=1200,
                    showlegend=True,
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1
                    ),

                    margin=dict(l=20, r=20, t=60, b=20)
                )

                # reverse depth
                fig.update_yaxes(autorange="reversed", title_text="Depth")
                fig.update_xaxes(showgrid=True, gridwidth=0.5)
                fig.update_yaxes(showgrid=True, gridwidth=0.5)
                st.plotly_chart(fig, use_container_width=True)


                # CROSSPLOT Heatmap
                st.markdown("### Actual vs Predicted Scatter")
                fig_cross = px.scatter(
                    x=y_test,
                    y=y_pred,
                    trendline="ols"
                )

                fig_cross.update_layout(
                    template="plotly_dark",
                    xaxis_title="Actual",
                    yaxis_title="Predicted"
                )

                st.plotly_chart(fig_cross, use_container_width=True)
                
                # CROSSPLOT
                st.markdown("### Prediction Density Heatmap")

                fig_cross = px.density_heatmap(
                    x=y_test,
                    y=y_pred,
                    nbinsx=40,
                    nbinsy=40,
                    color_continuous_scale="Turbo"
                )

                fig_cross.update_layout(
                    xaxis_title="Actual",
                    yaxis_title="Predicted",
                    height=500
                )

                st.plotly_chart(fig_cross, use_container_width=True)

                # SHAP (TREE MODELS ONLY)
                if run_shap and task_type == "Regression" and model_type in ["Random Forest", "XGBoost", "LightGBM"]:
                    st.markdown("### SHAP Explainability")

                    # SHAP Calculation
                    with st.spinner("Generating SHAP explainability..."):
                        trained_model = model.named_steps["model"]
                        if len(X_test) > MAX_SHAP_SAMPLES:
                            X_test_shap = X_test.sample(MAX_SHAP_SAMPLES, random_state=RANDOM_STATE)
                        else:
                            X_test_shap = X_test.copy()

                        preprocessor = model[:-1]
                        selector = model.named_steps["selector"]
                        def transform_features_only(pipeline, X):
                            X_temp = X.copy()
                            current_columns = list(X.columns)
                            for name, step in pipeline.named_steps.items():
                                if name == "model":
                                    break
                                X_temp = step.transform(X_temp)
                                if hasattr(step, "get_support"):
                                    support_mask = step.get_support()
                                    current_columns = list(
                                        np.array(current_columns)[support_mask]
                                    )
                                X_temp = pd.DataFrame(X_temp, index=getattr(X_temp, "index", X.index), columns=current_columns)
                            return X_temp

                        X_processed = transform_features_only(model, X_test_shap)
                        selected_features = np.array(features)[selector.get_support()]
                        if X_processed.shape[1] != len(selected_features):
                            st.error("SHAP feature mismatch detected.")
                            return
                        try:
                            explainer = shap.TreeExplainer(trained_model)
                            shap_values = explainer.shap_values(X_processed)

                            if isinstance(shap_values, list):
                                shap_values = shap_values[0]

                        except Exception:
                            explainer = shap.Explainer(
                                trained_model.predict,
                                X_processed
                            )

                            shap_result = explainer(X_processed)
                            shap_values = shap_result.values

                        # Handle possible list output
                        if isinstance(shap_values, list):
                            shap_values = shap_values[0]

                    # Theme Config
                    BG_FIG = "#0e1117"
                    BG_AX = "#111827"
                    TEXT = "#e5e7eb"
                    GRID = "#374151"
                    TITLE_SIZE = 14
                    LABEL_SIZE = 10
                    TICK_SIZE = 9
                    MAX_FEATURES = min(15, len(X_test.columns))

                    # Global Matplotlib Style
                    plt.rcParams.update({
                        "text.color": TEXT,
                        "axes.labelcolor": TEXT,
                        "xtick.color": TEXT,
                        "ytick.color": TEXT,
                        "font.size": LABEL_SIZE,
                        "axes.edgecolor": GRID
                    })

                    # Helper Styling Function
                    def style_shap_axis(ax, title):
                        ax.set_facecolor(BG_AX)
                        for spine in ax.spines.values():
                            spine.set_color(GRID)
                        ax.tick_params(
                            axis="both",
                            colors=TEXT,
                            labelsize=TICK_SIZE
                        )

                        ax.xaxis.label.set_color(TEXT)
                        ax.yaxis.label.set_color(TEXT)
                        ax.xaxis.label.set_size(LABEL_SIZE)
                        ax.yaxis.label.set_size(LABEL_SIZE)
                        ax.grid(alpha=0.15, linestyle="--")

                        plt.title(
                            title,
                            color=TEXT,
                            fontsize=TITLE_SIZE,
                            pad=14,
                            weight="bold"
                        )

                        try:
                            cbar = plt.gcf().axes[-1]
                            if cbar != ax:
                                cbar.tick_params(
                                    colors=TEXT,
                                    labelsize=TICK_SIZE
                                )

                                if hasattr(cbar, "yaxis"):
                                    cbar.yaxis.label.set_color(TEXT)
                                    cbar.yaxis.label.set_size(LABEL_SIZE)

                                cbar.set_facecolor(BG_AX)

                        except:
                            pass

                    # Feature Importance Table
                    trained_model = model.named_steps["model"]
                    importance_df = pd.DataFrame({
                        "Feature": selected_features,
                        "Importance": np.abs(shap_values).mean(axis=0)
                    })

                    importance_df = importance_df.sort_values(
                        "Importance",
                        ascending=False
                    ).reset_index(drop=True)

                    top_feature = importance_df.iloc[0]["Feature"]
                    st.info(f"Most influential feature: "f"**{top_feature}**")

                    # Layout
                    col1, col2 = st.columns([1.4, 1])

                    # Beeswarm Plot
                    with col1:
                        fig_shap = plt.figure(figsize=(10, 6), dpi=140)
                        fig_shap.patch.set_facecolor(BG_FIG)

                        selected_features = np.array(features)[
                            model.named_steps["selector"].get_support()
                        ]

                        X_shap = pd.DataFrame(X_processed, columns=selected_features)
                        shap.summary_plot(
                            shap_values,
                            X_shap,
                            show=False,
                            max_display=MAX_FEATURES,
                            cmap="cool"
                        )

                        ax = plt.gca()
                        style_shap_axis(ax, "SHAP Feature Impact")

                        plt.tight_layout()
                        st.pyplot(fig_shap, use_container_width=True)
                        plt.close(fig_shap)

                    # Bar Importance Plot
                    with col2:
                        fig_bar = plt.figure(figsize=(8, 6), dpi=140)
                        fig_bar.patch.set_facecolor(BG_FIG)
                        X_shap = pd.DataFrame(X_processed, columns=selected_features)
                        shap.summary_plot(
                            shap_values,
                            X_shap,
                            plot_type="bar",
                            show=False,
                            max_display=MAX_FEATURES
                        )

                        ax = plt.gca()
                        style_shap_axis(ax, "Mean |SHAP| Importance")
                        plt.tight_layout()
                        st.pyplot(fig_bar, use_container_width=True)
                        plt.close(fig_bar)

                    # Expandable Detailed Importance Table
                    with st.expander("Detailed SHAP Importance"):
                        importance_display = importance_df.copy()
                        importance_display["Importance"] = (
                            importance_display["Importance"]
                            .round(6)
                        )

                        st.dataframe(
                            importance_display,
                            use_container_width=True,
                            hide_index=True
                        )

                
                # REGRESSION RESULT TABLE
                st.markdown("### Regression Result Table")
                final_table = df_ml.copy()

                # Prediction full dataset
                final_table = prediction_df.copy()

                if target in df_ml_input.columns:
                    final_table[target] = df_ml_input.loc[final_table.index, target]

                def safe_predict(model, X):
                    X = X.copy()
                    X = X.replace([np.inf, -np.inf], np.nan)
                    for col in X.columns:
                        X[col] = pd.to_numeric(X[col], errors="coerce")

                    predictions = np.full(len(X), np.nan)
                    try:
                        valid_mask = ~X.isna().all(axis=1)
                        if valid_mask.any():
                            preds = model.predict(
                                X.loc[valid_mask]
                            )
                            predictions[valid_mask] = preds
                    except Exception as e:
                        st.warning(f"Prediction skipped for some rows: {e}")

                    return predictions
                final_table["Prediction"] = safe_predict(model, prediction_df[features])
                if model_type == "Random Forest":
                    X_pred_full = prediction_df[features]
                    valid_mask = X_pred_full.notna().all(axis=1)
                    prediction_std = np.full(
                        len(X_pred_full),
                        np.nan
                    )

                    if valid_mask.any():
                        X_pred_processed = transform_features_only(model, X_pred_full.loc[valid_mask])
                        ensemble_predictions = np.array([
                            estimator.predict(X_pred_processed)
                            for estimator in model.named_steps["model"].estimators_
                        ])
                        prediction_std[valid_mask] = (ensemble_predictions.std(axis=0))
                    final_table["Prediction_STD"] = prediction_std
                # Mark dataset split
                final_table["Dataset"] = "Prediction Only"

                train_idx = X_train.index.intersection(final_table.index)
                test_idx = X_test.index.intersection(final_table.index)

                final_table.loc[train_idx, "Dataset"] = "Train"
                final_table.loc[test_idx, "Dataset"] = "Test"

                # Residual hanya untuk test set
                final_table["Residual"] = np.nan
                final_table.loc[X_test.index, "Residual"] = (
                    final_table.loc[X_test.index, target] -
                    final_table.loc[X_test.index, "Prediction"]
                )
                ordered_cols = (
                    features +
                    [
                        target,
                        "Prediction",
                        "Prediction_STD",
                        "Residual",
                        "Dataset"
                    ]
                )
                ordered_cols = [
                    c for c in ordered_cols
                    if c in final_table.columns
                ]

                final_table = final_table[ordered_cols]      
                st.dataframe(final_table, use_container_width=True)
                csv = final_table.reset_index().to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Download Regression Results",
                    data=csv,
                    file_name="regression_results.csv",
                    mime="text/csv"
                )            

                # SAVE TO STATE (REGRESSION)
                # Tambahkan prefix manual
                final_table_prefixed = final_table.copy()
                prefix = f"ML_{model_type}_{target}_"

                final_table_prefixed.columns = [
                    f"{prefix}{col}"
                    for col in final_table_prefixed.columns
                ]
                
                # Save prediction as curve
                pred_series = pd.Series(
                    index=df.index,
                    dtype=float
                )

                pred_series.loc[final_table.index] = final_table["Prediction"]

                add_column("ML_Petro_Prediction", pred_series, overwrite=True)
                coverage_series = pd.Series(index=df.index, dtype=float)
                if "FeatureCoverage" in prediction_df.columns:
                    coverage_series.loc[prediction_df.index] = prediction_df["FeatureCoverage"]
                    add_column("ML_Feature_Coverage", coverage_series, overwrite=True)

                # Optional: residual
                if "Residual" in final_table.columns:
                    residual_series = pd.Series(
                        index=df.index,
                        dtype=float
                    )

                    residual_series.loc[final_table.index] = final_table["Residual"]
                    add_column("ML_Petro_Residual", residual_series, overwrite=True)

                # Save full table
                merge_df(final_table_prefixed)

                # Save metadata / model
                set_result("ml", "model", model)
                set_result("ml", "metadata", {
                    "task_type": task_type,
                    "model_type": model_type,
                    "features": features,
                    "target": target,
                    "prediction_mode": prediction_mode,
                    "selected_features": list(selected_features),
                    "depth_min": float(min_depth),
                    "depth_max": float(max_depth),
                    "training_samples": int(len(X_train)),
                    "test_samples": int(len(X_test))
                })
                set_result("ml", "metrics", {
                    "r2": float(r2),
                    "rmse": float(rmse),
                    "cv_mean": float(cv_scores.mean())
                })
                st.success("✅ Regression results saved to state!")
                
            # CLASSIFICATION
            elif task_type == "Classification":
                y = df_ml[target]

                # TARGET VALIDATION
                target_type = type_of_target(y)
                if target_type not in ["binary", "multiclass"]:
                    st.error(
                        "Selected target is continuous.\n\n"
                        "Classification requires discrete classes such as:\n"
                        "- Facies\n"
                        "- Lithology\n"
                        "- Reservoir / Non-reservoir\n"
                        "- Pay Zone detection"
                    )
                    st.stop()

                # encode label
                label_encoder = LabelEncoder()
                y_encoded = label_encoder.fit_transform(y)
                X = df_ml[features]
                y = pd.Series(y_encoded, index=X.index)

                X_train, X_test, y_train, y_test = safe_train_test_split(X, y, task_type=task_type)

                # MODEL DICTIONARY
                model = get_model(task_type, model_type)
                
                # TRAIN
                pipeline = build_pipeline(
                    model=model,
                    task_type="Classification",
                    n_features=X.shape[1],
                    prediction_mode=prediction_mode,
                    max_gap=max_gap
                )

                param_grid = get_param_grid(model_type)
                if len(param_grid) > 0:
                    tscv = TimeSeriesSplit(
                        n_splits=5,
                        gap=50
                    )

                    grid = GridSearchCV(
                        pipeline,
                        param_grid,
                        cv=tscv,
                        scoring="accuracy",
                        n_jobs=-1
                    )

                    grid.fit(X_train, y_train)
                    model = grid.best_estimator_
                    model.fit(X_train, y_train)
                    st.info(f"Best Params: {grid.best_params_}")

                else:

                    model = pipeline
                    model.fit(X_train, y_train)
                y_pred_encoded = model.predict(X_test)
                y_pred = label_encoder.inverse_transform(y_pred_encoded.astype(int))
                y_test = label_encoder.inverse_transform(y_test.astype(int))
                selector = model.named_steps["selector"]
                selected_mask = selector.get_support()
                selected_features = np.array(features)[selected_mask]
                acc = accuracy_score(y_test, y_pred)

                st.success("Model trained successfully!")
                st.metric("Accuracy", f"{acc:.3f}")

                # CROSS VALIDATION 
                cv_folds = min(5, y.value_counts().min())
                cv_folds = max(cv_folds, 2)
                cv_model = clone(model)

                tscv = TimeSeriesSplit(n_splits=5, gap=50)

                cv_scores = cross_val_score(
                    cv_model,
                    X_train,
                    y_train,
                    cv=tscv,
                    scoring="accuracy",
                    n_jobs=-1,
                    error_score="raise"
                )
                st.write("CV Accuracy Scores:", cv_scores)
                st.write("Mean CV Accuracy:", round(cv_scores.mean(), 3))

                # CLASSIFICATION REPORT
                st.markdown("### Classification Report")
                report = classification_report(y_test, y_pred, output_dict=True)
                report_df = pd.DataFrame(report).transpose()
                st.dataframe(report_df, use_container_width=True)
                
                # CONFUSION MATRIX
                st.markdown("### Confusion Matrix")
                cm = confusion_matrix(y_test, y_pred)

                fig_cm = px.imshow(
                    cm,
                    text_auto=True,
                    color_continuous_scale="Turbo",
                    template="plotly_dark"
                )

                fig_cm.update_layout(
                    xaxis_title="Predicted",
                    yaxis_title="Actual",
                    height=500
                )
                st.plotly_chart(fig_cm, use_container_width=True)

                # ROC CURVE (BINARY ONLY)
                if target_type == "binary" and hasattr(model, "predict_proba"):
                    st.markdown("### ROC Curve")
                    classes = model.named_steps["model"].classes_
                    positive_class_index = list(classes).index(1)
                    y_proba = model.predict_proba(X_test)[:, positive_class_index]
                    fpr, tpr, _ = roc_curve(y_test, y_proba)
                    roc_auc = auc(fpr, tpr)

                    fig_roc = px.line(
                        x=fpr,
                        y=tpr,
                        template="plotly_dark"
                    )

                    fig_roc.add_shape(
                        type="line",
                        line=dict(dash="dash"),
                        x0=0, y0=0, x1=1, y1=1
                    )

                    fig_roc.update_layout(
                        title=f"ROC Curve (AUC = {roc_auc:.3f})",
                        xaxis_title="False Positive Rate",
                        yaxis_title="True Positive Rate",
                        height=500
                    )

                    st.plotly_chart(fig_roc, use_container_width=True)

                debug_ml_tab(
                    df=df_ml,
                    features=features,
                    target=target,
                    task_type="Classification",
                    model_name=model_type,
                    X_train=X_train,
                    X_test=X_test,
                    y_train=y_train,
                    y_test=y_test,
                    y_pred=y_pred,
                    model=model
                )

            # Visualization
                st.markdown("### Pairplot (Colored by Class)")
                if len(features) <= 6:
                    sns.set_theme(style="dark")
                    pairplot_df = df_ml.sample(
                        min(len(df_ml), MAX_PAIRPLOT_ROWS),
                        random_state=RANDOM_STATE
                    )

                    g = sns.pairplot(
                        pairplot_df,
                        vars=features,
                        hue=target,
                        diag_kind="hist",
                        height=1.8,
                        plot_kws={"alpha": 0.6, "s": 20}
                    )

                    g.fig.patch.set_facecolor("#0e1117")
                    for ax in g.axes.flatten():
                        if ax:
                            ax.set_facecolor("#1e293b")
                            ax.tick_params(colors="white", labelsize=7)
                            ax.xaxis.label.set_color("white")
                            ax.yaxis.label.set_color("white")

                    st.pyplot(g.fig, use_container_width=True)
                    plt.close(g.fig)
                    
                # CROSSPLOT (CLASSIFICATION)
                if "GR" in df_ml.columns and "RHOB" in df_ml.columns:

                    st.markdown("### GR vs RHOB (Class Colored)")

                    fig, ax = plt.subplots()
                    fig.patch.set_facecolor("#0e1117")
                    ax.set_facecolor("#1e293b")

                    sns.scatterplot(
                        data=df_ml,
                        x="GR",
                        y="RHOB",
                        hue=target,
                        ax=ax
                    )

                    ax.set_title("GR vs RHOB", color="white")
                    ax.tick_params(colors="white")

                    st.pyplot(fig, use_container_width=True)
                    plt.close(fig)
                                  
                # FEATURE IMPORTANCE
                if model_type in ["Random Forest", "XGBoost"]:
                    st.subheader("Feature Importance")
                    trained_model = model.named_steps["model"]
                    importance_df = pd.DataFrame({
                        "Feature": selected_features,
                        "Importance": trained_model.feature_importances_
                    })

                    fig_imp = px.bar(
                        importance_df,
                        x="Importance",
                        y="Feature",
                        orientation="h",
                        template="plotly_dark"
                    )
                    st.plotly_chart(fig_imp, use_container_width=True)
                    
                if run_shap and model_type in ["Random Forest", "XGBoost"]:
                    st.subheader("SHAP Explainability")

                    # SELECTED FEATURES    
                    st.subheader("Selected Features")
                    selector = model.named_steps["selector"]
                    selected_mask = selector.get_support()
                    selected_features = np.array(features)[selected_mask]
                    selected_df = pd.DataFrame({"Selected Features": selected_features})

                    st.dataframe(selected_df, use_container_width=True)
                    trained_model = model.named_steps["model"]
                    if len(X_test) > MAX_SHAP_SAMPLES:

                        X_test_shap = X_test.sample(
                            MAX_SHAP_SAMPLES,
                            random_state=RANDOM_STATE
                        )

                    else:
                        X_test_shap = X_test.copy()

                    preprocessor = model[:-1]
                    selector = model.named_steps["selector"]

                    X_processed = preprocessor.transform(X_test_shap)

                    selected_features = np.array(features)[
                        selector.get_support()
                    ]

                    if X_processed.shape[1] != len(selected_features):
                        st.error("SHAP feature mismatch detected.")
                        return
                    explainer = shap.TreeExplainer(trained_model)
                    shap_values = explainer.shap_values(X_processed)
                    fig_shap = plt.figure()
                    fig_shap.patch.set_facecolor("#0e1117")

                    X_shap = pd.DataFrame(X_processed, columns=selected_features)
                    shap.summary_plot(shap_values, X_shap, show=False)
                    ax = plt.gca()
                    ax.set_facecolor("#1e293b")
                    ax.tick_params(colors="white")
                    st.pyplot(fig_shap)                
                    
                # CLASSIFICATION RESULT TABLE
                st.subheader("Classification Result Table")
                final_table = prediction_df.copy()
                if target in df_ml_input.columns:
                    final_table[target] = df_ml_input.loc[
                        final_table.index,
                        target
                    ]

                # PREDICTION
                pred_encoded = model.predict(prediction_df[features])
                final_table["Predicted_Class"] = (
                    label_encoder.inverse_transform(
                        pred_encoded.astype(int)
                    )
                )
                if hasattr(model, "predict_proba"):
                    probs = model.predict_proba(
                        prediction_df[features]
                    )
                    final_table["Confidence"] = probs.max(axis=1)
                else:
                    final_table["Confidence"] = np.nan

                # DATASET LABELING (🔥 FIXED)
                final_table["Dataset"] = "Prediction Only"
                train_idx = X_train.index.intersection(final_table.index)
                test_idx = X_test.index.intersection(final_table.index)

                final_table.loc[train_idx, "Dataset"] = "Train"
                final_table.loc[test_idx, "Dataset"] = "Test"

                # CORRECT / INCORRECT (TEST ONLY)
                final_table["Correct"] = np.nan
                valid_test_idx = test_idx.intersection(
                    final_table.dropna(subset=[target]).index
                )

                final_table.loc[
                    valid_test_idx,
                    "Correct"
                ] = (
                    final_table.loc[
                        valid_test_idx,
                        target
                    ] ==
                    final_table.loc[
                        valid_test_idx,
                        "Predicted_Class"
                    ]
                )

                # OPTIONAL ORDER
                ordered_cols = (
                    features +
                    [target, "Predicted_Class", "Confidence", "Correct", "Dataset"]
                )

                ordered_cols = [col for col in ordered_cols if col in final_table.columns]
                final_table = final_table[ordered_cols]
                st.dataframe(final_table, use_container_width=True)
                csv = (
                    final_table
                    .reset_index()
                    .to_csv(index=False)
                    .encode("utf-8")
                )

                st.download_button(
                    "Download Classification Results",
                    data=csv,
                    file_name="classification_results.csv",
                    mime="text/csv"
                )

                # SAVE TO STATE (CLASSIFICATION)
                final_table_prefixed = final_table.copy()
                final_table_prefixed.columns = [f"ML_{col}" for col in final_table_prefixed.columns]
                
                class_series = pd.Series(index=df.index, dtype=object)
                class_series.loc[final_table.index] = final_table["Predicted_Class"]
                add_column("ML_Class", class_series, overwrite=True)

                if "Confidence" in final_table.columns:
                    confidence_series = pd.Series(
                        index=df.index,
                        dtype=float
                    )
                    confidence_series.loc[final_table.index] = final_table["Confidence"]
                    add_column("ML_Confidence", confidence_series, overwrite=True)

                merge_df(final_table_prefixed)
                set_result("ml", "model", model)
                set_result("ml", "metadata", {
                    "task_type": task_type,
                    "model_type": model_type,
                    "features": features,
                    "target": target,
                    "prediction_mode": prediction_mode,
                    "selected_features": list(selected_features),
                    "depth_min": float(min_depth),
                    "depth_max": float(max_depth),
                    "training_samples": int(len(X_train)),
                    "test_samples": int(len(X_test))
                })
                set_result("ml", "metrics", {
                    "accuracy": float(acc),
                    "cv_mean": float(cv_scores.mean())
                })
                st.success("✅ Classification results saved to state!")

            # CLUSTERING
            else:
                if len(features) < 2:
                    st.error("Clustering requires at least 2 features.")
                    return 
                preprocessor = Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scaler", StandardScaler())
                ])

                preprocessor.fit(X)
                X_processed = preprocessor.transform(X)

                model = get_model(task_type, model_type)
                labels = model.fit_predict(X_processed)

                pipeline = Pipeline([
                    ("preprocessor", preprocessor),
                    ("model", model)
                ])
                model = pipeline
                cluster_df = df_ml.copy()
                cluster_df["Cluster"] = labels.astype(int)

                fig_cluster = px.scatter(
                    cluster_df,
                    x=features[0],
                    y=features[1],
                    color="Cluster"
                )
                st.plotly_chart(fig_cluster, use_container_width=True, config={"displayModeBar": False})
                debug_ml_tab(
                    df=cluster_df,
                    features=features,
                    task_type="Clustering",
                    model_name=model_type,
                    model=model
                )
                st.success("Clustering completed!")

            # Visualization
                st.subheader("Cluster Feature Relationship Matrix")
                pairplot_df = None

                if len(cluster_df) > 1:
                    pairplot_df = cluster_df.sample(
                        min(len(cluster_df), MAX_PAIRPLOT_ROWS),
                        random_state=RANDOM_STATE
                    )

                if pairplot_df is not None and len(features) <= 6 and len(pairplot_df) > 1:
                    g = sns.pairplot(
                        pairplot_df,
                        vars=features,
                        hue="Cluster",
                        diag_kind="hist",
                        height=1.7,
                        aspect=1,
                        plot_kws={
                            'alpha': 0.6,
                            's': 18,
                            'edgecolor': 'none'
                        },
                        diag_kws={
                            'fill': True
                        }
                    )

                    # ---- DARK BACKGROUND ----
                    g.fig.patch.set_facecolor("#0e1117")

                    for ax in g.axes.flatten():
                        if ax is not None:
                            ax.set_facecolor("#1e293b")
                            ax.tick_params(colors="white", labelsize=7)
                            ax.xaxis.label.set_color("white")
                            ax.yaxis.label.set_color("white")
                            ax.xaxis.label.set_size(8)
                            ax.yaxis.label.set_size(8)

                    # 🔥 FIX TITLE POSITION
                    g.fig.subplots_adjust(top=0.92)
                    g.fig.suptitle(
                        "Cluster-Based Feature Correlation Matrix",
                        color="white",
                        fontsize=12,
                        y=0.98
                    )

                    st.pyplot(g.fig, use_container_width=False)
                    plt.close(g.fig)

                else:
                    st.warning("Pairplot limited to 6 features maximum.")

                # PCA 2D CLUSTER PROJECTION
                st.subheader("PCA 2D Cluster Projection")
                X_processed = preprocessor.transform(X)
                if X_processed.shape[1] >= 2:
                    pca = PCA(n_components=2)
                    components = pca.fit_transform(X_processed)
                    cluster_df["PC1"] = components[:, 0]
                    cluster_df["PC2"] = components[:, 1]

                    fig, ax = plt.subplots(figsize=(4.5, 4), dpi=100)
                    fig.patch.set_facecolor("#0e1117")
                    ax.set_facecolor("#1e293b")

                    sns.scatterplot(
                        data=cluster_df,
                        x="PC1",
                        y="PC2",
                        hue="Cluster",
                        s=25,
                        alpha=0.8,
                        ax=ax
                    )

                    ax.set_title("2D PCA Projection of Clusters", color="white", fontsize=10)
                    ax.set_xlabel("PC1", color="white", fontsize=9)
                    ax.set_ylabel("PC2", color="white", fontsize=9)

                    ax.tick_params(colors="white", labelsize=8)
                    plt.tight_layout()
                    st.pyplot(fig, use_container_width=False)
                    plt.close(fig)

                else:
                    st.warning("PCA requires at least 2 samples and 2 features.")

                # DENDROGRAM
                if model_type == "Hierarchical Clustering":
                    st.markdown("### Dendrogram")
                    X_processed = preprocessor.transform(X)
                    MAX_DENDRO_ROWS = 2000

                    if len(X_processed) > MAX_DENDRO_ROWS:
                        sample_idx = np.random.RandomState(RANDOM_STATE).choice(
                            len(X_processed),
                            MAX_DENDRO_ROWS,
                            replace=False
                        )

                        dendro_data = X_processed[sample_idx]

                    else:
                        dendro_data = X_processed

                    linked = linkage(dendro_data, method="ward")
                    fig, ax = plt.subplots(figsize=(10,5))
                    fig.patch.set_facecolor("#0e1117")
                    ax.set_facecolor("#1e293b")

                    dendrogram(linked, ax=ax)
                    ax.set_title("Hierarchical Clustering", color="white")
                    ax.tick_params(colors="white")
                    st.pyplot(fig)
                    plt.close(fig)
                    
                # CLUSTERING RESULT TABLE
                st.markdown("### Clustering Result Table")
                final_table = cluster_df.copy()
                st.dataframe(final_table, use_container_width=True)
                csv = final_table.reset_index().to_csv(index=False).encode("utf-8")

                st.download_button(
                    "Download Clustering Results",
                    data=csv,
                    file_name="clustering_results.csv",
                    mime="text/csv"
                )

                # SAVE TO STATE (CLUSTERING)
                final_table_prefixed = final_table.copy()
                final_table_prefixed.columns = [f"ML_{col}" for col in final_table_prefixed.columns]
                cluster_series = pd.Series(index=df.index, dtype=float)
                cluster_series.loc[cluster_df.index] = cluster_df["Cluster"]
                cluster_curve_name = f"ML_{model_type}_Cluster"

                add_column(
                    cluster_curve_name,
                    cluster_series,
                    overwrite=True
                )

                merge_df(final_table_prefixed)
                set_result("ml", "model", model)
                st.success("✅ Clustering results saved to state!")

        except Exception as e:
            st.exception(e)
            st.error("ML pipeline failed. Check logs/debug output.")