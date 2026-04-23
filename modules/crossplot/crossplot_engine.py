import plotly.graph_objects as go
import pandas as pd
import numpy as np

from utils.state_manager import _get_state
from utils.state_manager import  get_grouped_curve_options

from .hover_function import build_crossplot_hover

# ======================================================
# HELPER FUNCTION – format regression equation
# ======================================================
def format_equation(reg_type, coef, poly_order=None):
    if reg_type == "Linear":
        a, b = coef
        return f"y = {a:.3f}x + {b:.3f}"
    elif reg_type == "Log-Log":
        a, b = coef
        return f"y = 10^({b:.3f}) * x^{a:.3f}"
    elif reg_type == "Log-Linear":
        a, b = coef
        return f"y = {a:.3f} * log10(x) + {b:.3f}"
    elif reg_type == "Power Law":
        a, b = coef
        return f"y = 10^{b:.3f} * x^{a:.3f}"
    elif reg_type == "Polynomial":
        terms = [f"{coef[i]:.3f}x^{poly_order-i}" for i in range(poly_order)]
        terms.append(f"{coef[-1]:.3f}")
        return "y = " + " + ".join(terms)
    else:
        return ""

# ======================================================
# CROSSPLOT FUNCTION
# ======================================================
def create_crossplot(
    df,
    x,
    y,
    config,
    color=None,
    title="Crossplot",
    colormap="Viridis",
    x_scale="linear",
    y_scale="linear",
    show_grid=True,
    x_range=None,
    y_range=None,
    regression=False,
    regression_type="Linear",
    poly_order=2,
):
    same_curve = x == y

    # =====================================
    # SAFE COLUMN SELECTION (ANTI DUPLICATE)
    # =====================================

    if same_curve:

        cols = [x]

        if color and color != x:
            cols.append(color)

        cols_with_depth = cols.copy()

        if "DEPTH" in df.columns:
            cols_with_depth.append("DEPTH")

        df_plot = df[cols_with_depth].copy()

        df_plot["__X__"] = df_plot[x]
        df_plot["__Y__"] = df_plot[x]

    else:

        cols = [x, y]

        if color and color not in cols:
            cols.append(color)

        cols_with_depth = cols.copy()

        if "DEPTH" in df.columns:
            cols_with_depth.append("DEPTH")

        df_plot = df[cols_with_depth].copy()

        df_plot["__X__"] = df_plot[x]
        df_plot["__Y__"] = df_plot[y]

    # Log scale filtering
    if x_scale == "log":
        df_plot = df_plot[df_plot[x] > 0]
    if y_scale == "log":
        df_plot = df_plot[df_plot[y] > 0]
    df_plot = df_plot.dropna()

    # Remove constant color
    if color and color in df_plot.columns and df_plot[color].nunique() <= 1:
        color = None

    # ===============================
    # CREATE FIGURE
    # ===============================
    fig = go.Figure()

    # ===============================
    # HOVER (REUSE SHARED FUNCTION)
    # ===============================
    customdata, hovertemplate, hover_cols = build_crossplot_hover(df_plot, config)

    # Scatter trace
    scatter_kwargs = dict(x=df_plot[x], y=df_plot[y], mode="markers", name="Data")
    if color is None:
        scatter_kwargs["marker"] = dict(size=6, color="#22d3ee")
    else:
        scatter_kwargs["marker"] = dict(size=6, color=df_plot[color], colorscale=colormap, showscale=True)
    fig.add_trace(go.Scatter(
        **scatter_kwargs,
        customdata=customdata,
        hovertemplate=hovertemplate
    ))

    # ===============================
    # REGRESSION / TRENDLINE
    # ===============================
    # Regression / Trendline
    if regression and len(df_plot) > 2 and not same_curve:
        try:
            X = df_plot[x].values
            Y = df_plot[y].values
            eq_str = ""
            X_fit, Y_fit = None, None

            # URUTKAN X untuk semua tipe
            X_sorted_idx = np.argsort(X)
            X_sorted = X[X_sorted_idx]
            Y_sorted = Y[X_sorted_idx]

            if regression_type == "Linear":
                coef = np.polyfit(X_sorted, Y_sorted, 1)
                X_fit = np.linspace(X_sorted.min(), X_sorted.max(), 400)
                Y_fit = np.polyval(coef, X_fit)
                eq_str = format_equation("Linear", coef)

            elif regression_type == "Log-Log":
                coef = np.polyfit(np.log10(X_sorted), np.log10(Y_sorted), 1)
                X_fit = np.linspace(X_sorted.min(), X_sorted.max(), 400)
                Y_fit = 10 ** (coef[1] + coef[0] * np.log10(X_fit))
                eq_str = format_equation("Log-Log", coef)

            elif regression_type == "Log-Linear":
                coef = np.polyfit(np.log10(X_sorted), Y_sorted, 1)
                X_fit = np.linspace(X_sorted.min(), X_sorted.max(), 400)
                Y_fit = coef[1] + coef[0] * np.log10(X_fit)
                eq_str = format_equation("Log-Linear", coef)

            elif regression_type == "Power Law":
                coef = np.polyfit(np.log10(X_sorted), np.log10(Y_sorted), 1)
                X_fit = np.linspace(X_sorted.min(), X_sorted.max(), 400)
                Y_fit = 10 ** coef[1] * X_fit ** coef[0]
                eq_str = format_equation("Power Law", coef)

            elif regression_type == "Polynomial":
                coeffs = np.polyfit(X_sorted, Y_sorted, poly_order)
                poly_fn = np.poly1d(coeffs)
                X_fit = np.linspace(X_sorted.min(), X_sorted.max(), 400)
                Y_fit = poly_fn(X_fit)
                eq_str = format_equation("Polynomial", coeffs, poly_order)

            # R²
            Y_interp = np.interp(X_sorted, X_fit, Y_fit)
            r2 = 1 - np.sum((Y_sorted - Y_interp) ** 2) / np.sum((Y_sorted - np.mean(Y_sorted)) ** 2)

            # Add trendline on top of scatter
            fig.add_trace(go.Scatter(
                x=X_fit,
                y=Y_fit,
                mode="lines",
                line=dict(color="red", width=3),
                name=f"{eq_str}<br>R²={r2:.3f}",
                legendgroup="regression",
                showlegend=True,
            ))

        except Exception:
            pass


    # ===============================
    # AXIS SETTINGS
    # ===============================
    fig.update_xaxes(
        title=x,
        type=x_scale,
        showgrid=show_grid,
        range=(np.log10(x_range).tolist() if x_scale=="log" and x_range else x_range),
    )
    fig.update_yaxes(
        title=y,
        type=y_scale,
        showgrid=show_grid,
        range=(np.log10(y_range).tolist() if y_scale=="log" and y_range else y_range),
    )

    # ===============================
    # LAYOUT
    # ===============================
    fig.update_layout(
        title=title,
        template="plotly_dark",
        height=500,
        margin=dict(l=60, r=40, t=50, b=50),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )

    return fig


# ======================================================
# HISTOGRAM FUNCTION
# ======================================================
def create_histogram(df, col, title=None, bins=50):
    df_plot = df[[col]].dropna()
    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=df_plot[col],
            nbinsx=bins,
            marker_color="#22d3ee",
            name=col,
        )
    )
    fig.update_layout(
        title=title if title else f"{col} Distribution",
        xaxis_title=col,
        yaxis_title="Count",
        template="plotly_dark",
        height=400,
    )
    return fig


import plotly.graph_objects as go
import numpy as np
import pandas as pd


def _ensure_series(df, col):
    if col is None:
        return None

    if isinstance(col, list):
        col = col[0]

    data = df[col]

    # 🔥 HANDLE duplicate column case
    if isinstance(data, pd.DataFrame):
        # ambil kolom pertama saja
        data = data.iloc[:, 0]

    return data.squeeze()

def create_3d_crossplot(
    df,
    x,
    y,
    z,
    config,
    color=None,
    colormap="Viridis",
    x_scale="linear",
    y_scale="linear",
    z_scale="linear",
    x_range=None,
    y_range=None,
    z_range=None,
    color_range=None,   # 🔥 NEW
    point_size=4,
    opacity=0.8,
    title="3D Crossplot"
):
    import numpy as np
    import plotly.graph_objects as go
    from .hover_function import build_crossplot_hover

    df_plot = df.copy()

    # 🔥 remove duplicate columns
    if not df_plot.columns.is_unique:
        df_plot = df_plot.loc[:, ~df_plot.columns.duplicated()]

    def _safe_col(c):
        if isinstance(c, list):
            return c[0]
        return c

    x = _safe_col(x)
    y = _safe_col(y)
    z = _safe_col(z)
    color = _safe_col(color)

    cols = [c for c in [x, y, z, color] if c and c in df_plot.columns]

    if "DEPTH" in df_plot.columns:
        cols.append("DEPTH")

    df_plot = df_plot[cols].dropna()

    if df_plot.empty:
        return go.Figure()

    # =========================
    # SERIES
    # =========================
    x_series = _ensure_series(df_plot, x)
    y_series = _ensure_series(df_plot, y)
    z_series = _ensure_series(df_plot, z)
    color_series = _ensure_series(df_plot, color) if color else None

    # =========================
    # HOVER
    # =========================
    customdata, hovertemplate, hover_cols = build_crossplot_hover(df_plot, config)

    # =========================
    # MARKER
    # =========================
    if color_series is not None:
        marker = dict(
            size=point_size,
            color=color_series,
            colorscale=colormap,
            opacity=opacity,
            colorbar=dict(title=color),
            cmin=color_range[0] if color_range else None,
            cmax=color_range[1] if color_range else None
        )
    else:
        marker = dict(
            size=point_size,
            color="cyan",
            opacity=opacity
        )

    # =========================
    # FIGURE
    # =========================
    fig = go.Figure()

    fig.add_trace(go.Scatter3d(
        x=x_series,
        y=y_series,
        z=z_series,
        mode="markers",
        marker=marker,
        customdata=customdata,
        hovertemplate=hovertemplate,
        name="Data"
    ))

    # =========================
    # AXIS
    # =========================
    def _log_range(r):
        return np.log10(r).tolist() if r else None

    scene = dict(
        xaxis=dict(
            title=x,
            type="log" if x_scale == "log" else "linear",
            range=_log_range(x_range) if x_scale == "log" else x_range
        ),
        yaxis=dict(
            title=y,
            type="log" if y_scale == "log" else "linear",
            range=_log_range(y_range) if y_scale == "log" else y_range
        ),
        zaxis=dict(
            title=z,
            type="log" if z_scale == "log" else "linear",
            range=_log_range(z_range) if z_scale == "log" else z_range
        )
    )

    fig.update_layout(
        scene=scene,
        template="plotly_dark",
        height=700,
        margin=dict(l=0, r=0, b=0, t=40),
        meta=dict(hover_cols=hover_cols)
    )

    return fig