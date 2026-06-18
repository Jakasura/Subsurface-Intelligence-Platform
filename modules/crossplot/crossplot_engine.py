from modules.crossplot.crossplot_helpers import build_colorbar, _get_curve_unit
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from utils.state_manager import _get_state
from utils.state_manager import  get_grouped_curve_options

from plotly.subplots import make_subplots
from scipy.stats import gaussian_kde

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
    color_range=None,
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

        scatter_kwargs["marker"] = dict(
            size=6,
            color="#22d3ee"
        )

    else:

        marker_dict = dict(
            size=6,
            color=df_plot[color],
            colorscale=colormap,
            showscale=True,
            colorbar=build_colorbar(color),
        )

        if color_range:
            marker_dict["cmin"] = color_range[0]
            marker_dict["cmax"] = color_range[1]
        scatter_kwargs["marker"] = marker_dict
        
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


from scipy.stats import (
    gaussian_kde,
    skew,
    kurtosis,
    norm,
)

def get_curve_color(curve):

    curve = curve.upper()

    if "GR" in curve:
        return "#00ff00"

    if "RHOB" in curve:
        return "#ff9900"

    if "NPHI" in curve:
        return "#00ffff"

    if "RT" in curve:
        return "#ff4444"

    if "DT" in curve:
        return "#ffff00"

    return "#22d3ee"


def interpret_distribution(skewness):

    if skewness > 1:
        return "Strong Right Skew"

    elif skewness > 0.5:
        return "Moderate Right Skew"

    elif skewness < -1:
        return "Strong Left Skew"

    elif skewness < -0.5:
        return "Moderate Left Skew"

    return "Approximately Symmetric"

# ======================================================
# HISTOGRAM PRO
# ======================================================
def create_histogram(
    df,
    col,
    unit="",
    title=None,
    bins=50,
    bin_method="Auto",
    hist_mode="Count",
    show_kde=True,
    show_cdf=False,
    show_gaussian=True,
    log_x=False,
):
    """
    Advanced Histogram Analysis
    """

    df_plot = df[[col]].dropna()

    if df_plot.empty:
        return go.Figure(), None

    values_raw = df_plot[col].values

    if log_x:

        values_raw = values_raw[values_raw > 0]

        if len(values_raw) == 0:
            return go.Figure(), None


    values = values_raw

    if log_x:
        values_log = np.log10(values)
    else:
        values_log = values
    # ==================================================
    # AUTO BIN WIDTH (Freedman–Diaconis)
    # ==================================================
    if bin_method == "Auto":
        q25, q75 = np.percentile(values_log, [25,75])
        iqr = q75 - q25
        if iqr > 0:
            bin_width = (2 * iqr * len(values) ** (-1/3))
            if bin_width > 0:

                bins = int(
                    np.ceil(
                        (values_log.max()-values_log.min())
                        / bin_width
                    )
                )
                bins = max(10, min(bins, 200))
        else:
            bins = 50


    # ==================================================
    # Statistics
    # ==================================================
    q1 = np.percentile(values, 25)
    q3 = np.percentile(values, 75)

    iqr = q3 - q1

    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    outliers = (
        (values < lower) |
        (values > upper)
    ).sum()

    stats = {
        "Count": len(values),

        "Mean": values.mean(),
        "Median": np.median(values),

        "Std": values.std(),

        "Min": values.min(),
        "Max": values.max(),

        "Q1": q1,
        "Q3": q3,

        "P10": np.percentile(values, 10),
        "P50": np.percentile(values, 50),
        "P90": np.percentile(values, 90),

        "Bins": bins,

        "IQR": iqr,

        "Skewness": skew(values),
        "Kurtosis": kurtosis(values),

        "Outliers": int(outliers),
        "OutlierPct": outliers / len(values) * 100,
    }

    stats["Distribution"] = interpret_distribution(stats["Skewness"])

    stats["CV"] = (
        stats["Std"] / stats["Mean"] * 100
        if stats["Mean"] != 0
        else np.nan
    )


    # ==================================================
    # Histogram Mode
    # ==================================================
    histnorm = None

    if hist_mode == "Percent":
        histnorm = "percent"

    elif hist_mode == "Density":
        histnorm = "probability density"

    elif hist_mode == "Probability":
        histnorm = "probability"

    # ==================================================
    # Figure
    # ==================================================
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        row_heights=[0.85, 0.15],
        vertical_spacing=0.03,
    )
    lower_plot = lower
    upper_plot = upper
    fig.add_vrect(
        x0=lower_plot,
        x1=upper_plot,
        fillcolor="green",
        opacity=0.05,
        line_width=0,
    )
    # ==================================================
    # Histogram
    # ==================================================
    curve_color = get_curve_color(col)

    fig.add_trace(
        go.Histogram(
            x=values,
            xbins=dict(
                start=values.min(),
                end=values.max(),
                size=(values.max()-values.min())/bins
            ),
            histnorm=histnorm,
            marker=dict(
                color=curve_color,
                line=dict(width=1),
            ),
            opacity=0.85,
            name="Histogram",
        ),
        row=1,
        col=1,
    )

    # ==================================================
    # KDE Curve
    # ==================================================
    if log_x:

        x_kde = np.logspace(
            np.log10(values.min()),
            np.log10(values.max()),
            300
        )

    else:

        x_kde = np.linspace(
            values.min(),
            values.max(),
            300
        )
    if show_kde and len(values) > 10:

        if log_x:

            y_kde = gaussian_kde(np.log10(values))(np.log10(x_kde))

        else:

            y_kde = gaussian_kde(values)(x_kde)

        if hist_mode == "Count":

            if log_x:

                bin_range = (
                    np.log10(values.max())
                    -
                    np.log10(values.min())
                )

            else:

                bin_range = (
                    values.max()
                    -
                    values.min()
                )


            y_kde *= len(values) * (
                bin_range / bins
            )

        fig.add_trace(
            go.Scatter(
                x=x_kde,
                y=y_kde,
                mode="lines",
                name="KDE",
                line=dict(width=3),
                hovertemplate=
                "<b>KDE Density</b><br>"
                f"{col}: %{{x:.4f}}<br>"
                "Density: %{y:.4f}"
                "<extra></extra>",
            ),
            row=1,
            col=1,
        )

    if show_gaussian and len(values) > 10:

        mu, sigma = norm.fit(values)

        if log_x:

            gauss = norm.pdf(
                np.log10(x_kde),
                np.log10(values).mean(),
                np.log10(values).std()
            )

        else:

            gauss = norm.pdf(
                x_kde,
                mu,
                sigma
            )

        if hist_mode == "Count":

            if log_x:

                bin_range = (
                    np.log10(values.max())
                    -
                    np.log10(values.min())
                )

            else:

                bin_range = (
                    values.max()
                    -
                    values.min()
                )


            gauss *= len(values) * (
                bin_range / bins
            )

        fig.add_trace(
            go.Scatter(
                x=x_kde,
                y=gauss,
                mode="lines",
                name="Gaussian Fit",
                line=dict(
                    dash="dot",
                    width=2
                ),
                hovertemplate=
                "<b>Gaussian Fit</b><br>"
                "X: %{x:.4f}<br>"
                "Y: %{y:.4f}"
                "<extra></extra>",
            ),
            row=1,
            col=1,
        )

    if show_cdf:

        sorted_vals = np.sort(values)

        cdf = (
            np.arange(
                1,
                len(sorted_vals)+1
            )
            / len(sorted_vals)
        )

        fig.add_trace(
            go.Scatter(
                x=sorted_vals,
                y=cdf,
                mode="lines",
                name="CDF",
                hovertemplate=
                "<b>CDF</b><br>"
                "Value: %{x:.4f}<br>"
                "Probability: %{y:.2%}"
                "<extra></extra>",
            ),
            row=1,
            col=1,
        )

    # ==================================================
    # Mean / Median / Percentiles
    # ==================================================
    markers = [
        ("Mean", stats["Mean"], "red"),
        ("Median", stats["Median"], "yellow"),
        ("P10", stats["P10"], "orange"),
        ("P90", stats["P90"], "lime"),
    ]

    for label, value, color in markers:

        if log_x:
            annotation_x = np.log10(value)
        else:
            annotation_x = value


        fig.add_vline(
            x=value,
            line_width=4,
            line_dash="dash",
            line_color=color,
            row=1,
            col=1,
        )


        fig.add_annotation(
            x=annotation_x,
            y=1,
            xref="x",
            yref="paper",
            text=label,
            showarrow=False,
            yshift=15,
            font=dict(
                size=12,
                color=color
            ),
            xanchor="center",
        )

    # ==================================================
    # Boxplot
    # ==================================================
    fig.add_trace(
        go.Box(
            x=values,
            orientation="h",
            boxpoints="outliers",
            quartilemethod="inclusive",
            notched=True,
            name=f"{col} Boxplot",
            marker_size=5,
            hovertemplate=
            "<b>Boxplot</b><br>"
            f"{col}: %{{x:.4f}}"
            "<extra></extra>",
        ),
        row=2,
        col=1,
    )

    # ==================================================
    # Labels
    # ==================================================
    xlabel = col

    if unit:
        xlabel += f" ({unit})"

    ylabel = (
        "Count"
        if hist_mode == "Count"
        else hist_mode
    )

    fig.update_layout(
        title=title or f"{col} Distribution",
        template="plotly_dark",
        height=650,
        showlegend=True,
        margin=dict(
            l=40,
            r=40,
            t=60,
            b=40,
        ),
    )

    fig.update_xaxes(
        title_text=xlabel,
        row=2,
        col=1,
    )

    fig.update_yaxes(
        title_text=ylabel,
        row=1,
        col=1,
    )

    if log_x:

        fig.update_xaxes(
            type="log",
            tickformat="~g",
            exponentformat="none",
            showgrid=True,
            minor=dict(showgrid=True),
            row=1,
            col=1,
        )

        fig.update_xaxes(
            type="log",
            tickformat="~g",
            exponentformat="none",
            showgrid=True,
            minor=dict(showgrid=True),
            row=2,
            col=1,
        )

    return fig, stats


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
        color_unit = _get_curve_unit(color)

        color_title = (
            f"{color} ({color_unit})"
            if color_unit
            else color
        )

        marker = dict(
            size=point_size,
            color=color_series,
            colorscale=colormap,
            opacity=opacity,

            colorbar=dict(
                title=color_title
            ),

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
            range=_log_range(z_range) if z_scale == "log" else z_range,
            autorange="reversed"   # 🔥 DEPTH convention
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