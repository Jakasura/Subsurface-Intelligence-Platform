import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
import matplotlib.pyplot as plt
import shap
from plotly.subplots import make_subplots

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import (
    r2_score, mean_squared_error,
    accuracy_score, confusion_matrix
)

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
from sklearn.metrics import roc_curve, auc

# Clustering
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.decomposition import PCA
from scipy.cluster.hierarchy import dendrogram, linkage

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_regression, f_classif
from sklearn.model_selection import GridSearchCV, learning_curve

from ..debug.debug_ml_tab import debug_ml_tab

# ==============================
# State Manager
# ==============================
from utils.state_manager import (
    get_df,
    add_column,
    set_result,
    get_meta,
    get_grouped_curve_options,
    merge_df,
)

MAX_PAIRPLOT_ROWS = 1000
MAX_SHAP_SAMPLES = 2000
RANDOM_STATE = 42

# =========================================================
# PIPELINE BUILDER
# =========================================================
def build_pipeline(model, task_type, n_features):

    if task_type == "Regression":
        selector_score = f_regression
    else:
        selector_score = f_classif

    valid_k = max(
        1,
        min(n_features, 10)
    )

    pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),

        ("scaler", StandardScaler()),

        ("selector", SelectKBest(
            score_func=selector_score,
            k=valid_k
        )),

        ("model", model)
    ])

    return pipe

# =========================================================
# PARAMETER GRID
# =========================================================
def get_param_grid(model_type):

    grids = {

        "Random Forest": {
            "model__n_estimators": [100, 300],
            "model__max_depth": [None, 10, 20]
        },

        "XGBoost": {
            "model__n_estimators": [100, 300],
            "model__learning_rate": [0.03, 0.1],
            "model__max_depth": [3, 6]
        },

        "LightGBM": {
            "model__n_estimators": [100, 300],
            "model__learning_rate": [0.03, 0.1]
        },

        "Support Vector Regression": {
            "model__C": [0.1, 1, 10],
            "model__gamma": ["scale", "auto"]
        },

        "Support Vector Machine": {
            "model__C": [0.1, 1, 10]
        },

        "k-Nearest Neighbors": {
            "model__n_neighbors": [3, 5, 7]
        }
    }

    return grids.get(model_type, {})

def render_ml_tab():

    st.subheader("Petrophysics Machine Learning Suite")
    df = get_df()

    if df is None or df.empty or df.shape[1] == 0:
        st.warning("Dataset Empty / Not Available.")
        st.stop()

    # remove duplicate columns
    df = df.loc[:, ~df.columns.duplicated()].copy()

    # replace ONLY numeric columns (FIX BUG AMBIGUOUS ARRAY)
    num_cols = df.select_dtypes(include=[np.number]).columns
    if len(num_cols) > 0:
        df[num_cols] = df[num_cols].replace(-999.25, np.nan)

    if df.empty:
        st.warning("No data available.")
        return

    # 🔥 REMOVE DUPLICATE COLS (CRITICAL FIX)
    df = df.loc[:, ~df.columns.duplicated()].copy()

    options = get_grouped_curve_options()

    # =====================================================
    # TASK TYPE
    # =====================================================
    task_type = st.selectbox(
        "Select ML Task",
        ["Regression", "Classification", "Clustering"],
        key="ml_task"
    )

    # all_cols = df.columns.tolist()

    target = None
    if task_type != "Clustering":
        target = st.selectbox("Select Target Curve:", options, key="ml_target")

    features = st.multiselect("Select Feature Curves:", options, key="ml_features")

    run_shap = st.checkbox(
        "Enable SHAP Explainability",
        value=False
    )

    # =====================================================
    # DEPTH FILTER
    # =====================================================
    st.markdown("### Depth Interval Filter")
    min_depth = st.number_input("Min Depth", value=float(df.index.min()))
    max_depth = st.number_input("Max Depth", value=float(df.index.max()))

    df = df[(df.index >= min_depth) & (df.index <= max_depth)]

    # =====================================================
    # MODEL OPTIONS
    # =====================================================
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

    # =====================================================
    # MODEL GUIDANCE (SHOW BEFORE TRAIN)
    # =====================================================
    if task_type == "Classification":

        st.markdown("### Model Guidance")

        model_guide = {
            "Logistic Regression":
                "- ✔ Good for binary classification with linear boundary.\n"
                "- ✔ Fast and interpretable.\n"
                "- ❌ Not ideal for complex non-linear facies.",

            "Random Forest":
                "- ✔ Best general-purpose classifier for well logs.\n"
                "- ✔ Handles non-linearity & noisy logs.\n"
                "- ✔ Recommended for lithology/facies prediction.",

            "XGBoost":
                "- ✔ High-performance boosting model.\n"
                "- ✔ Very powerful for complex geology.\n"
                "- ✔ Industry-level performance.",

            "Support Vector Machine":
                "- ✔ Good for small-medium datasets.\n"
                "- ✔ Works well with clear class separation.\n"
                "- ❌ Slower on large datasets.",

            "k-Nearest Neighbors":
                "- ✔ Simple distance-based method.\n"
                "- ✔ Works well if clusters are clearly separated.\n"
                "- ❌ Sensitive to scaling."
        }

        st.info(model_guide[model_type])

    # =====================================================
    # TRAIN
    # =====================================================
    if st.button("Train Model"):

        if len(features) == 0:
            st.warning("Select at least one feature.")
            return

        if task_type != "Clustering":
            if target in features:
                st.warning("Target cannot be a feature.")
                return
            df_ml = df[features + [target]].dropna()
        else:
            df_ml = df[features].dropna()

        if df_ml.empty:
            st.error("No valid data after cleaning.")
            return

        X = df_ml[features]

        # =====================================================
        # REGRESSION
        # =====================================================
        if task_type == "Regression":

            y = df_ml[target]

            model_dict = {
                "Linear Regression": LinearRegression(),
                "Ridge Regression": Ridge(),
                "Lasso Regression": Lasso(),
                "Decision Tree": DecisionTreeRegressor(
                    random_state=42
                ),

                "Random Forest": RandomForestRegressor(
                    n_estimators=300,
                    random_state=42
                ),

                "Artificial Neural Network": MLPRegressor(
                    hidden_layer_sizes=(64,64),
                    max_iter=500,
                    random_state=42
                ),
                "XGBoost": XGBRegressor(
                    n_estimators=300,
                    random_state=42,
                    verbosity=0
                ),
                "LightGBM": LGBMRegressor(
                    n_estimators=300,
                    verbose=-1,
                    random_state=42
                ),
                "Support Vector Regression": SVR(),
            }

            model = model_dict[model_type]
            # =============================
            # SPLIT
            # =============================
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.3, random_state=42
            )

            pipeline = build_pipeline(
                model=model,
                task_type="Regression",
                n_features=X.shape[1]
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
                model.fit(X_train, y_train)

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

        # =====================================================
        # Visualization
        # =====================================================
            # =============================
            # PAIRPLOT
            # =============================
            st.markdown("### Pairplot (Feature Relationships)")

            if len(features) <= 6:  # avoid overload

                # =========================================================
                # Theme Config
                # =========================================================
                BG_FIG = "#0e1117"
                BG_AX = "#111827"

                TEXT = "#e5e7eb"
                GRID = "#374151"

                SCATTER = "#60a5fa"
                KDE = "#38bdf8"

                TITLE_SIZE = 12
                LABEL_SIZE = 9
                TICK_SIZE = 7

                # =========================================================
                # Seaborn Theme
                # =========================================================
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

                # =========================================================
                # Pairplot
                # =========================================================
                pairplot_df = df_ml.sample(
                    min(len(df_ml), MAX_PAIRPLOT_ROWS),
                    random_state=RANDOM_STATE
                )
                g = sns.pairplot(
                    pairplot_df[features + [target]],

                    diag_kind="kde",

                    # plot size
                    height=1,
                    aspect=1,

                    # scatter styling
                    plot_kws={
                        "alpha": 0.7,
                        "s": 35,
                        "color": SCATTER,
                        "edgecolor": "none"
                    },

                    # diagonal KDE styling
                    diag_kws={
                        "fill": True,
                        "color": KDE,
                        "alpha": 0.7
                    }
                )

                # =========================================================
                # Figure Styling
                # =========================================================
                g.fig.patch.set_facecolor(BG_FIG)

                # spacing antar subplot
                g.fig.subplots_adjust(
                    top=0.97,
                    wspace=0.08,
                    hspace=0.08
                )

                # overall figure size
                g.fig.set_size_inches(12, 12)

                # =========================================================
                # Axes Styling
                # =========================================================
                for ax_row in g.axes:
                    for ax in ax_row:

                        if ax is None:
                            continue

                        ax.set_facecolor(BG_AX)

                        # ticks
                        ax.tick_params(
                            colors=TEXT,
                            labelsize=TICK_SIZE
                        )

                        # axis labels
                        ax.xaxis.label.set_color(TEXT)
                        ax.yaxis.label.set_color(TEXT)

                        ax.xaxis.label.set_size(LABEL_SIZE)
                        ax.yaxis.label.set_size(LABEL_SIZE)

                        # grid
                        ax.grid(
                            alpha=0.15,
                            linestyle="--"
                        )

                        # spines
                        for spine in ax.spines.values():
                            spine.set_color(GRID)

                # =========================================================
                # Streamlit Render
                # =========================================================
                st.pyplot(g.fig, use_container_width=True)
                plt.close(g.fig)

            # =============================
            # CORRELATION HEATMAP
            # =============================
            st.markdown("### Feature Correlation Heatmap")

            fig_corr = px.imshow(
                df_ml[features + [target]].corr(),
                text_auto=True,
                color_continuous_scale="RdBu_r"
            )
            fig_corr.update_layout(height=500)
            st.plotly_chart(fig_corr, use_container_width=True)

            # =============================
            # CROSS VALIDATION
            # =============================
            st.markdown("### Cross Validation")
            st.write(f"R²: {r2:.3f}")
            st.write(f"RMSE: {rmse:.3f}")

            cv_folds = min(5, len(X_train))
            cv_scores = cross_val_score(model, X, y, cv=cv_folds, n_jobs=-1)
            st.write("CV R² Scores:", cv_scores)
            st.write("Mean CV R²:", cv_scores.mean())

            # =============================
            # RESIDUAL ANALYSIS (PROPER VERSION)
            # =============================
            st.markdown("### Residual Analysis")

            residual = y_test - y_pred

            fig, axes = plt.subplots(1, 3, figsize=(18, 5))
            fig.patch.set_facecolor("#0e1117")

            # Histogram
            axes[0].set_facecolor("#1e293b")
            sns.histplot(residual, kde=True, ax=axes[0], color="#22d3ee")
            axes[0].set_title("Residual Distribution", color="white")
            axes[0].tick_params(colors="white")

            # Residual vs Predicted
            axes[1].set_facecolor("#1e293b")
            sns.scatterplot(x=y_pred, y=residual, ax=axes[1], color="#f97316")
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

            # =============================
            # FEATURE IMPORTANCE
            # =============================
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

            # =============================
            # FEATURE IMPORTANCE (RF only)
            # =============================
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

            # =============================
            # FULL WELL PLOT
            # =============================
            st.markdown("### Logs + Prediction (Multi Track)")

            df_plot = df_ml.copy()
            df_plot["Prediction"] = model.predict(X)

            depth = df_plot.index

            # =========================================================
            # AUTO TRACK GROUPING
            # =========================================================
            gr_curves = []
            density_curves = []
            neutron_curves = []
            resistivity_curves = []
            sonic_curves = []
            other_curves = []

            for curve in features:

                c = curve.upper()

                if any(x in c for x in ["GR", "Gamma Ray", "ICGR"]):
                    gr_curves.append(curve)

                elif any(x in c for x in ["RHOB", "DEN"]):
                    density_curves.append(curve)

                elif any(x in c for x in ["NPHI", "NEU", "PHI"]):
                    neutron_curves.append(curve)

                elif any(x in c for x in ["RT", "RES", "ILD", "LLD"]):
                    resistivity_curves.append(curve)

                elif any(x in c for x in ["DT", "DTC", "DTS", "SONIC", "DTCO", "DTSM"]):
                    sonic_curves.append(curve)

                else:
                    other_curves.append(curve)

            # =========================================================
            # TRACK COUNT
            # =========================================================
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

            # =========================================================
            # CREATE SUBPLOTS
            # =========================================================
            fig = make_subplots(
                rows=1,
                cols=n_tracks,
                shared_yaxes=True,
                horizontal_spacing=0.03,
                subplot_titles=track_titles
            )

            track_idx = 1

            # =========================================================
            # TRACK 1 — GR
            # =========================================================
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

            # =========================================================
            # TRACK 2 — RHOB + NPHI
            # =========================================================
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
                    autorange="reversed",
                    title_text="RHOB / NPHI",
                    row=1,
                    col=track_idx
                )

                track_idx += 1

            # =========================================================
            # TRACK 3 — RESISTIVITY
            # =========================================================
            if resistivity_curves:

                for curve in resistivity_curves:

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
                    type="log",
                    title_text="Resistivity",
                    row=1,
                    col=track_idx
                )

                track_idx += 1

            # =========================================================
            # TRACK 4 — SONIC
            # =========================================================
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

            # =========================================================
            # TRACK 5 — OTHER
            # =========================================================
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

            # =========================================================
            # FINAL TRACK — PREDICTION
            # =========================================================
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

            fig.update_xaxes(
                title_text=target,
                row=1,
                col=track_idx
            )

            # =========================================================
            # GLOBAL LAYOUT
            # =========================================================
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

                margin=dict(
                    l=20,
                    r=20,
                    t=60,
                    b=20
                )
            )

            # reverse depth
            fig.update_yaxes(
                autorange="reversed",
                title_text="Depth"
            )

            # grid styling
            fig.update_xaxes(
                showgrid=True,
                gridwidth=0.5
            )

            fig.update_yaxes(
                showgrid=True,
                gridwidth=0.5
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            # =============================
            # CROSSPLOT Heatmap
            # =============================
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
            
            # =============================
            # CROSSPLOT
            # =============================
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

            # =====================================================
            # SHAP (TREE MODELS ONLY)
            # =====================================================
            if run_shap and task_type == "Regression" and model_type in ["Random Forest", "XGBoost", "LightGBM"]:

                st.markdown("### SHAP Explainability")

                # =========================================================
                # SHAP Calculation
                # =========================================================
                with st.spinner("Generating SHAP explainability..."):

                    trained_model = model.named_steps["model"]
                    if len(X_test) > MAX_SHAP_SAMPLES:

                        X_test_shap = X_test.sample(
                            MAX_SHAP_SAMPLES,
                            random_state=RANDOM_STATE
                        )

                    else:
                        X_test_shap = X_test.copy()

                    X_processed = model[:-1].transform(X_test_shap)
                    explainer = shap.TreeExplainer(trained_model)
                    shap_values = explainer.shap_values(X_processed)

                    # Handle possible list output
                    if isinstance(shap_values, list):
                        shap_values = shap_values[0]

                # =========================================================
                # Theme Config
                # =========================================================
                BG_FIG = "#0e1117"
                BG_AX = "#111827"

                TEXT = "#e5e7eb"
                GRID = "#374151"

                TITLE_SIZE = 14
                LABEL_SIZE = 10
                TICK_SIZE = 9

                MAX_FEATURES = min(15, len(X_test.columns))

                # =========================================================
                # Global Matplotlib Style
                # =========================================================
                plt.rcParams.update({
                    "text.color": TEXT,
                    "axes.labelcolor": TEXT,
                    "xtick.color": TEXT,
                    "ytick.color": TEXT,
                    "font.size": LABEL_SIZE,
                    "axes.edgecolor": GRID
                })

                # =========================================================
                # Helper Styling Function
                # =========================================================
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

                    ax.grid(
                        alpha=0.15,
                        linestyle="--"
                    )

                    plt.title(
                        title,
                        color=TEXT,
                        fontsize=TITLE_SIZE,
                        pad=14,
                        weight="bold"
                    )

                    # Style colorbar if exists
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

                # =========================================================
                # Feature Importance Table
                # =========================================================
                trained_model = model.named_steps["model"]

                importance_df = pd.DataFrame({
                    "Feature": selected_features,
                    "Importance": trained_model.feature_importances_
                })

                importance_df = importance_df.sort_values(
                    "Importance",
                    ascending=False
                ).reset_index(drop=True)

                top_feature = importance_df.iloc[0]["Feature"]

                st.info(
                    f"Most influential feature: "
                    f"**{top_feature}**"
                )

                # =========================================================
                # Layout
                # =========================================================
                col1, col2 = st.columns([1.4, 1])

                # =========================================================
                # Beeswarm Plot
                # =========================================================
                with col1:

                    fig_shap = plt.figure(
                        figsize=(10, 6),
                        dpi=140
                    )

                    fig_shap.patch.set_facecolor(BG_FIG)

                    X_shap = pd.DataFrame(
                        X_processed,
                        columns=selected_features[:X_processed.shape[1]]
                    )

                    shap.summary_plot(
                        shap_values,
                        X_shap,
                        show=False,
                        max_display=MAX_FEATURES,
                        cmap="cool"
                    )

                    ax = plt.gca()

                    style_shap_axis(
                        ax,
                        "SHAP Feature Impact"
                    )

                    plt.tight_layout()

                    st.pyplot(
                        fig_shap,
                        use_container_width=True
                    )

                    plt.close(fig_shap)

                # =========================================================
                # Bar Importance Plot
                # =========================================================
                with col2:

                    fig_bar = plt.figure(
                        figsize=(8, 6),
                        dpi=140
                    )

                    fig_bar.patch.set_facecolor(BG_FIG)

                    X_shap = pd.DataFrame(
                        X_processed,
                        columns=selected_features[:X_processed.shape[1]]
                    )

                    shap.summary_plot(
                        shap_values,
                        X_shap,
                        plot_type="bar",
                        show=False,
                        max_display=MAX_FEATURES
                    )

                    ax = plt.gca()

                    style_shap_axis(
                        ax,
                        "Mean |SHAP| Importance"
                    )

                    plt.tight_layout()

                    st.pyplot(
                        fig_bar,
                        use_container_width=True
                    )

                    plt.close(fig_bar)

                # =========================================================
                # Expandable Detailed Importance Table
                # =========================================================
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

            # =====================================================
            # REGRESSION RESULT TABLE
            # =====================================================
            st.markdown("### Regression Result Table")

            final_table = df_ml.copy()

            # Prediction full dataset
            final_table["Prediction"] = model.predict(X)

            # Mark dataset split
            final_table["Dataset"] = "Train"
            final_table.loc[X_test.index, "Dataset"] = "Test"

            # Residual hanya untuk test set
            final_table["Residual"] = np.nan
            final_table.loc[X_test.index, "Residual"] = (
                final_table.loc[X_test.index, target] -
                final_table.loc[X_test.index, "Prediction"]
            )
            
            # Reorder columns
            ordered_cols = (
                features +
                [target, "Prediction", "Residual", "Dataset"]
            )

            final_table = final_table[ordered_cols]            

            st.dataframe(final_table, use_container_width=True)

            csv = final_table.reset_index().to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Regression Results",
                data=csv,
                file_name="regression_results.csv",
                mime="text/csv"
            )            

            # ==============================
            # SAVE TO STATE (REGRESSION)
            # ==============================
            # Tambahkan prefix manual
            final_table_prefixed = final_table.copy()
            final_table_prefixed.columns = [f"ML_Petro_{col}" for col in final_table_prefixed.columns]

            
            # Save prediction as curve
            pred_series = pd.Series(
                index=df.index,
                dtype=float
            )

            pred_series.loc[final_table.index] = final_table["Prediction"]

            add_column(
                "ML_Petro_Prediction",
                pred_series,
                overwrite=True
            )

            # Optional: residual
            if "Residual" in final_table.columns:
                residual_series = pd.Series(
                    index=df.index,
                    dtype=float
                )

                residual_series.loc[final_table.index] = final_table["Residual"]

                add_column(
                    "ML_Petro_Residual",
                    residual_series,
                    overwrite=True
                )

            # Save full table
            merge_df(final_table_prefixed)

            # Save metadata / model
            set_result("ml", "model", model)
            set_result("ml", "metrics", {
                "r2": float(r2),
                "rmse": float(rmse),
                "cv_mean": float(cv_scores.mean())
            })

            st.success("✅ Regression results saved to state!")
            
        # =====================================================
        # CLASSIFICATION
        # =====================================================            
        elif task_type == "Classification":

            from sklearn.metrics import (
                accuracy_score,
                confusion_matrix,
                classification_report,
                roc_curve,
                auc
            )
            from sklearn.utils.multiclass import type_of_target

            y = df_ml[target]

            # =====================================================
            # TARGET VALIDATION
            # =====================================================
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

            # =====================================================
            # MODEL DICTIONARY
            # =====================================================
            model_dict = {
                "Logistic Regression": LogisticRegression(max_iter=1000),
                "Random Forest": RandomForestClassifier(
                    n_estimators=300,
                    random_state=42
                ),
                "XGBoost": XGBClassifier(
                    eval_metric="logloss",
                    random_state=42,
                    verbosity=0
                ),
                "Support Vector Machine": SVC(probability=True),
                "k-Nearest Neighbors": KNeighborsClassifier()
            }

            model = model_dict[model_type]

            # =====================================================
            # SPLIT
            # =====================================================
            X_train, X_test, y_train, y_test = train_test_split(
                X, y,
                test_size=0.3,
                random_state=42,
                stratify=y  # 🔥 important for classification
            )

            # =====================================================
            # TRAIN
            # =====================================================
            pipeline = build_pipeline(
                model=model,
                task_type="Classification",
                n_features=X.shape[1]
            )

            param_grid = get_param_grid(model_type)

            if len(param_grid) > 0:

                grid = GridSearchCV(
                    pipeline,
                    param_grid,
                    cv=5,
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
            y_pred = model.predict(X_test)
            selector = model.named_steps["selector"]
            selected_mask = selector.get_support()
            selected_features = np.array(features)[selected_mask]
            acc = accuracy_score(y_test, y_pred)

            st.success("Model trained successfully!")
            st.metric("Accuracy", f"{acc:.3f}")

            # =====================================================
            # CROSS VALIDATION
            # =====================================================
            cv_folds = min(5, y.value_counts().min())
            cv_folds = max(cv_folds, 2)
            cv_scores = cross_val_score(model, X, y, cv=cv_folds, n_jobs=-1)
            st.write("CV Accuracy Scores:", cv_scores)
            st.write("Mean CV Accuracy:", round(cv_scores.mean(), 3))

            # =====================================================
            # CLASSIFICATION REPORT
            # =====================================================
            st.markdown("### Classification Report")

            report = classification_report(y_test, y_pred, output_dict=True)
            report_df = pd.DataFrame(report).transpose()

            st.dataframe(report_df, use_container_width=True)

            # =====================================================
            # CONFUSION MATRIX
            # =====================================================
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

            # =====================================================
            # ROC CURVE (BINARY ONLY)
            # =====================================================
            if target_type == "binary" and hasattr(model, "predict_proba"):

                st.markdown("### ROC Curve")

                classes = model.classes_
                positive_class_index = 1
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

        # =====================================================
        # Visualization
        # =====================================================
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
                    diag_kind="kde",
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
                
            # =============================
            # CROSSPLOT (CLASSIFICATION)
            # =============================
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
                
            # =============================
            # ROC CURVE (BINARY ONLY)
            # =============================
            if len(np.unique(y)) == 2:

                if hasattr(model, "predict_proba"):
                    y_proba = model.predict_proba(X_test)

                    fpr, tpr, _ = roc_curve(y_test, y_proba[:,1])
                    roc_auc = auc(fpr, tpr)

                    st.markdown("### ROC Curve")

                    fig, ax = plt.subplots()
                    fig.patch.set_facecolor("#0e1117")
                    ax.set_facecolor("#1e293b")

                    ax.plot(fpr, tpr)
                    ax.plot([0,1], [0,1], linestyle="--")

                    ax.set_title(f"ROC Curve (AUC = {roc_auc:.2f})", color="white")
                    ax.tick_params(colors="white")

                    st.pyplot(fig, use_container_width=True)
                    plt.close(fig)
             
            # =============================
            # FEATURE IMPORTANCE
            # =============================
            if model_type in ["Random Forest", "XGBoost"]:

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
                    orientation="h",
                    template="plotly_dark"
                )

                st.plotly_chart(fig_imp, use_container_width=True)
                

            # =============================
            # SHAP (CLASSIFICATION)
            # =============================
            if run_shap and model_type in ["Random Forest", "XGBoost"]:

                st.markdown("### SHAP Explainability")

                # =============================
                # SELECTED FEATURES
                # =============================
                st.markdown("### Selected Features")

                selector = model.named_steps["selector"]

                selected_mask = selector.get_support()

                selected_features = np.array(features)[selected_mask]

                selected_df = pd.DataFrame({
                    "Selected Features": selected_features
                })

                st.dataframe(selected_df, use_container_width=True)

                trained_model = model.named_steps["model"]
                if len(X_test) > MAX_SHAP_SAMPLES:

                    X_test_shap = X_test.sample(
                        MAX_SHAP_SAMPLES,
                        random_state=RANDOM_STATE
                    )

                else:
                    X_test_shap = X_test.copy()

                X_processed = model[:-1].transform(X_test_shap)
                explainer = shap.TreeExplainer(trained_model)
                shap_values = explainer.shap_values(X_processed)

                fig_shap = plt.figure()
                fig_shap.patch.set_facecolor("#0e1117")

                X_shap = pd.DataFrame(
                    X_processed,
                    columns=selected_features[:X_processed.shape[1]]
                )

                shap.summary_plot(
                    shap_values,
                    X_shap,
                    show=False
                )

                ax = plt.gca()
                ax.set_facecolor("#1e293b")
                ax.tick_params(colors="white")

                st.pyplot(fig_shap)                
                
            # =====================================================
            # CLASSIFICATION RESULT TABLE
            # =====================================================
            st.markdown("### Classification Result Table")

            final_table = df_ml.copy()

            # Predict class
            final_table["Predicted_Class"] = model.predict(X)

            # Predict probability (kalau tersedia)
            if hasattr(model, "predict_proba"):
                probs = model.predict_proba(X)
                final_table["Confidence"] = probs.max(axis=1)
            else:
                final_table["Confidence"] = np.nan

            # Mark dataset split
            final_table["Dataset"] = "Train"
            final_table.loc[X_test.index, "Dataset"] = "Test"

            # Correct / Incorrect (test only)
            final_table["Correct"] = np.nan
            final_table.loc[X_test.index, "Correct"] = (
                final_table.loc[X_test.index, target] ==
                final_table.loc[X_test.index, "Predicted_Class"]
            )

            st.dataframe(final_table, use_container_width=True)
            csv = final_table.reset_index().to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Classification Results",
                data=csv,
                file_name="classification_results.csv",
                mime="text/csv"
            )                

            # ==============================
            # SAVE TO STATE (CLASSIFICATION)
            # ==============================
            final_table_prefixed = final_table.copy()
            final_table_prefixed.columns = [f"ML_{col}" for col in final_table_prefixed.columns]
            
            class_series = pd.Series(
                index=df.index,
                dtype=object
            )

            class_series.loc[final_table.index] = final_table["Predicted_Class"]

            add_column(
                "ML_Class",
                class_series,
                overwrite=True
            )

            if "Confidence" in final_table.columns:
                confidence_series = pd.Series(
                    index=df.index,
                    dtype=float
                )

                confidence_series.loc[final_table.index] = final_table["Confidence"]

                add_column(
                    "ML_Confidence",
                    confidence_series,
                    overwrite=True
                )

            merge_df(final_table_prefixed)

            set_result("ml", "model", model)
            set_result("ml", "metrics", {
                "accuracy": float(acc),
                "cv_mean": float(cv_scores.mean())
            })

            st.success("✅ Classification results saved to state!")

        # =====================================================
        # CLUSTERING
        # =====================================================
        else:  # Clustering

            model_dict = {
                "K-Means": KMeans(
                    n_clusters=4,
                    random_state=42
                ),
                "DBSCAN": DBSCAN(),
                "Hierarchical Clustering": AgglomerativeClustering(n_clusters=4)
            }

            model = model_dict[model_type]

            pipeline = Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("model", model)
            ])

            labels = pipeline.fit_predict(X)
            model = pipeline
            df_ml["Cluster"] = labels

            fig_cluster = px.scatter(
                df_ml,
                x=features[0],
                y=features[1] if len(features) > 1 else features[0],
                color="Cluster"
            )

            debug_ml_tab(
                df=df_ml,
                features=features,
                task_type="Clustering",
                model_name=model_type,
                model=model
            )
        # =====================================================
        # Visualization
        # =====================================================
            st.success("Clustering completed!")
            st.markdown("### Cluster Feature Relationship Matrix")

            pairplot_df = df_ml.sample(
                min(len(df_ml), MAX_PAIRPLOT_ROWS),
                random_state=RANDOM_STATE
            )

            if len(features) <= 6:
                g = sns.pairplot(
                    pairplot_df,
                    vars=features,
                    hue="Cluster",
                    diag_kind="kde",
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

            # =====================================
            # PCA 2D CLUSTER PROJECTION
            # =====================================
            st.markdown("### PCA 2D Cluster Projection")

            pca = PCA(n_components=2)
            X_processed = pipeline[:-1].transform(X)
            components = pca.fit_transform(X_processed)
            df_ml["PC1"] = components[:, 0]
            df_ml["PC2"] = components[:, 1]

            # 🔥 KECILKAN CANVAS + DPI
            fig, ax = plt.subplots(figsize=(4.5, 4), dpi=100)

            fig.patch.set_facecolor("#0e1117")
            ax.set_facecolor("#1e293b")

            sns.scatterplot(
                data=df_ml,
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
            # =====================================
            # DENDROGRAM
            # =====================================
            if model_type == "Hierarchical Clustering":
                st.markdown("### Dendrogram")
                X_processed = pipeline[:-1].transform(X)
                linked = linkage(X_processed, method="ward")
                fig, ax = plt.subplots(figsize=(10,5))
                fig.patch.set_facecolor("#0e1117")
                ax.set_facecolor("#1e293b")

                dendrogram(linked, ax=ax)
                ax.set_title("Hierarchical Clustering", color="white")
                ax.tick_params(colors="white")

                st.pyplot(fig)
                plt.close(fig)
                
            # =====================================================
            # CLUSTERING RESULT TABLE
            # =====================================================
            st.markdown("### Clustering Result Table")
            final_table = df_ml.copy()
            st.dataframe(final_table, use_container_width=True)
            csv = final_table.reset_index().to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Clustering Results",
                data=csv,
                file_name="clustering_results.csv",
                mime="text/csv"
            )

            # ==============================
            # SAVE TO STATE (CLUSTERING)
            # ==============================
            final_table_prefixed = final_table.copy()
            final_table_prefixed.columns = [f"ML_{col}" for col in final_table_prefixed.columns]
            cluster_series = pd.Series(
                index=df.index,
                dtype=float
            )

            cluster_series.loc[df_ml.index] = df_ml["Cluster"]

            add_column(
                "ML_Cluster",
                cluster_series,
                overwrite=True
            )

            merge_df(final_table_prefixed)
            set_result("ml", "model", model)
            st.success("✅ Clustering results saved to state!")