import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
import matplotlib.pyplot as plt
import shap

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

from .debug.debug_ml_tab import debug_ml_tab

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


def render_ml_tab():

    st.subheader("Petrophysics Machine Learning Suite")

    # ===============================
    # GET DF FROM STATE (SAFE FIX)
    # ===============================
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

    depth_col = get_meta("depth_column", "DEPT")

    if df.empty:
        st.warning("No data available.")
        return

    # 🔥 REMOVE DUPLICATE COLS (CRITICAL FIX)
    df = df.loc[:, ~df.columns.duplicated()].copy()

    df = df.replace(-999.25, np.nan)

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
                "Decision Tree": DecisionTreeRegressor(),
                "Random Forest": RandomForestRegressor(n_estimators=300),
                "XGBoost": XGBRegressor(n_estimators=300),
                "LightGBM": LGBMRegressor(n_estimators=300),
                "Support Vector Regression": SVR(),
                "Artificial Neural Network": MLPRegressor(hidden_layer_sizes=(64,64), max_iter=500)
            }

            model = model_dict[model_type]
            # =============================
            # SPLIT
            # =============================
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.3, random_state=42
            )

            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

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
                sns.set_theme(style="dark")
                g = sns.pairplot(
                    df_ml[features + [target]],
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
                        ax.xaxis.label.set_size(8)                   # 🔥 kecilkan label
                        ax.yaxis.label.set_size(8)
                st.pyplot(g.fig)
                plt.clf()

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

            cv_scores = cross_val_score(model, X, y, cv=5)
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
            st.pyplot(fig)
            plt.clf()

            # =============================
            # FEATURE IMPORTANCE
            # =============================
            if model_type in ["Random Forest", "XGBoost", "LightGBM", "Decision Tree"]:

                st.markdown("### Feature Importance")

                importance_df = pd.DataFrame({
                    "Feature": features,
                    "Importance": model.feature_importances_
                }).sort_values("Importance", ascending=False)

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

                importance_df = pd.DataFrame({
                    "Feature": features,
                    "Importance": model.feature_importances_
                }).sort_values("Importance", ascending=False)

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

            fig = go.Figure()

            for curve in features:
                fig.add_trace(go.Scatter(
                    x=df_plot[curve],
                    y=df_plot.index,
                    mode="lines",
                    name=curve
                ))

            fig.add_trace(go.Scatter(
                x=df_plot[target],
                y=df_plot.index,
                mode="lines",
                name="Actual"
            ))

            fig.add_trace(go.Scatter(
                x=df_plot["Prediction"],
                y=df_plot.index,
                mode="lines",
                name="Prediction"
            ))

            fig.update_layout(
                template="plotly_dark",
                yaxis=dict(autorange="reversed"),
                height=800
            )

            st.plotly_chart(fig, use_container_width=True)

            # =============================
            # CROSSPLOT Heatmap
            # =============================
            st.markdown("### Actual vs Predicted")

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
            st.markdown("### Actual vs Predicted")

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
            if task_type == "Regression" and model_type in ["Random Forest", "XGBoost", "LightGBM"]:

                st.markdown("### SHAP Explainability")

                explainer = shap.TreeExplainer(model)
                shap_values = explainer.shap_values(X_test)

                fig_shap = plt.figure()
                fig_shap.patch.set_facecolor("#0e1117")

                shap.summary_plot(shap_values, X_test, show=False)

                ax = plt.gca()
                ax.set_facecolor("#1e293b")
                ax.tick_params(colors="white")
                ax.xaxis.label.set_size(8)                   # 🔥 kecilkan label
                ax.yaxis.label.set_size(8)

                st.pyplot(fig_shap)
                plt.clf()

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
            add_column("ML_Petro_Prediction", final_table["Prediction"], overwrite=True)

            # Optional: residual
            if "Residual" in final_table.columns:
                add_column("ML_Petro_Residual", final_table["Residual"], overwrite=True)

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
                "Random Forest": RandomForestClassifier(n_estimators=300),
                "XGBoost": XGBClassifier(eval_metric="logloss"),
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
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

            acc = accuracy_score(y_test, y_pred)

            st.success("Model trained successfully!")
            st.metric("Accuracy", f"{acc:.3f}")

            # =====================================================
            # CROSS VALIDATION
            # =====================================================
            cv_scores = cross_val_score(model, X, y, cv=5)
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

                y_proba = model.predict_proba(X_test)[:, 1]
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
            # =============================
            # PAIRPLOT (CLASSIFICATION)
            # =============================
            st.markdown("### Pairplot (Colored by Class)")

            if len(features) <= 6:

                sns.set_theme(style="dark")

                g = sns.pairplot(
                    df_ml,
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

                st.pyplot(g.fig)
                plt.clf()
                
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

                st.pyplot(fig)
                plt.clf()
                
                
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

                    st.pyplot(fig)
                    plt.clf()
             
            # =============================
            # FEATURE IMPORTANCE
            # =============================
            if model_type in ["Random Forest", "XGBoost"]:

                st.markdown("### Feature Importance")

                importance_df = pd.DataFrame({
                    "Feature": features,
                    "Importance": model.feature_importances_
                }).sort_values("Importance", ascending=False)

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
            if model_type in ["Random Forest", "XGBoost"]:

                st.markdown("### SHAP Explainability")

                explainer = shap.TreeExplainer(model)
                shap_values = explainer.shap_values(X_test)

                fig_shap = plt.figure()
                fig_shap.patch.set_facecolor("#0e1117")

                shap.summary_plot(shap_values, X_test, show=False)

                ax = plt.gca()
                ax.set_facecolor("#1e293b")
                ax.tick_params(colors="white")

                st.pyplot(fig_shap)
                plt.clf()
                
                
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
            
            add_column("ML_Class", final_table["Predicted_Class"], overwrite=True)

            if "Confidence" in final_table.columns:
                add_column("ML_Confidence", final_table["Confidence"], overwrite=True)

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
                "K-Means": KMeans(n_clusters=4),
                "DBSCAN": DBSCAN(),
                "Hierarchical Clustering": AgglomerativeClustering(n_clusters=4)
            }

            model = model_dict[model_type]
            labels = model.fit_predict(X)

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
            # =====================================
            # FIT MODEL FIRST
            # =====================================
            clusters = model.fit_predict(X)
            df_ml["Cluster"] = clusters

            st.success("Clustering completed!")

            # =====================================
            # PAIRPLOT
            # =====================================
            st.markdown("### Cluster Feature Relationship Matrix")

            if len(features) <= 6:
                g = sns.pairplot(
                    df_ml,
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
            components = pca.fit_transform(X)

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

            # 🔥 HILANGKAN WHITESPACE
            plt.tight_layout()

            st.pyplot(fig, use_container_width=False)
            plt.close(fig)
            # =====================================
            # DENDROGRAM
            # =====================================
            if model_type == "Hierarchical Clustering":

                st.markdown("### Dendrogram")

                linked = linkage(X, method="ward")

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

            # Cluster sudah dibuat sebelumnya
            # df_ml["Cluster"] = model.fit_predict(X)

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
            
            add_column("ML_Cluster", df_ml["Cluster"], overwrite=True)

            merge_df(final_table_prefixed)

            set_result("ml", "model", model)

            st.success("✅ Clustering results saved to state!")
    print(df.dtypes)
    print(df.select_dtypes(include=["object"]).head())