import plotly.graph_objects as go
import numpy as np
from scipy.stats import gaussian_kde
from modules.reservoir.core.uncertainty import compute_percentiles

# =========================================================
# INTERNAL SAFE CLEANER
# =========================================================
def _clean_numeric_series(series):

    if series is None:
        return np.array([])

    data = np.asarray(series)

    # flatten
    data = data.ravel()

    # remove non-finite
    data = data[np.isfinite(data)]

    return data.astype(float)


# =========================================================
# SINGLE HISTOGRAM
# =========================================================
def plot_histogram(df, percentiles, scenario_name=None, column="oiip"):

    title = f"{column.upper()} Distribution"
    if scenario_name:
        title += f" - {scenario_name}"

    # =========================
    # SAFE DATA
    # =========================
    data = _clean_numeric_series(df[column])

    fig = go.Figure()

    # =========================
    # EMPTY SAFETY
    # =========================
    if len(data) == 0:

        fig.update_layout(
            template="plotly_dark",
            height=500,

            title=dict(
                text=f"{title}<br><sup>No valid data available</sup>",
                x=0.5,
                font=dict(size=18, color="#ef4444")
            ),

            xaxis=dict(
                title="OIIP",
                showgrid=True,
                gridcolor="rgba(255,255,255,0.05)"
            ),

            yaxis=dict(
                title="Probability Density",
                showgrid=True,
                gridcolor="rgba(255,255,255,0.05)"
            ),

            legend=dict(
                orientation="v",
                y=0.98,
                x=0.98,
                xanchor="right",
                yanchor="top",
                bgcolor="rgba(0,0,0,0.4)",
                bordercolor="rgba(255,255,255,0.1)",
                borderwidth=1
            ),

            margin=dict(l=40, r=40, t=60, b=40),
            bargap=0.05
        )

        return fig

    # =========================
    # HISTOGRAM
    # =========================
    fig.add_trace(go.Histogram(
        x=data,
        nbinsx=60,
        histnorm="probability density",
        marker=dict(
            color="#4D4C4A",
            line=dict(width=1, color="#22d3ee")
        ),
        opacity=0.4,
        name="Distribution"
    ))

    # =========================
    # KDE (SAFE)
    # =========================
    use_kde = False

    if len(data) >= 2:
        try:

            # variance safety
            if np.std(data) > 0:

                kde = gaussian_kde(data)

                x_min = data.min()
                x_max = data.max()

                # identical-value safety
                if x_min == x_max:
                    x_min -= 1
                    x_max += 1

                x_range = np.linspace(x_min, x_max, 200)
                y_kde = kde(x_range)

                fig.add_trace(go.Scatter(
                    x=x_range,
                    y=y_kde,
                    mode="lines",
                    line=dict(color="#f97316", width=3),
                    name="Density"
                ))

                use_kde = True

        except Exception:
            pass

    # =========================
    # PERCENTILE LINES
    # =========================
    p10 = percentiles.get("P10", np.nan)
    p50 = percentiles.get("P50", np.nan)
    p90 = percentiles.get("P90", np.nan)

    for label, val, dash, color, width, pos in [
        ("P10", p10, "dash", "#16def9", 2, "top left"),
        ("P50", p50, "solid", "#ff0000", 3, "top"),
        ("P90", p90, "dash", "#16def9", 2, "top right")
    ]:

        if np.isfinite(val):

            fig.add_vline(
                x=val,
                line_dash=dash,
                line_color=color,
                line_width=width,
                annotation_text=f"{label}<br>{val:,.0f}",
                annotation_position=pos,
                annotation_font=dict(size=14, color=color)
            )

    # =========================
    # STATS BOX
    # =========================
    mean = np.mean(data)
    std = np.std(data)

    fig.add_annotation(
        xref="paper", yref="paper",
        x=0.98,
        y=0.80,
        text=(
            f"<b>Stats</b><br>"
            f"Mean: {mean:,.0f}<br>"
            f"Std: {std:,.0f}"
        ),
        showarrow=False,
        align="right",
        font=dict(size=14, color="white"),
        bgcolor="rgba(0,0,0,0.5)",
        bordercolor="rgba(255,255,255,0.1)",
        borderwidth=1
    )

    # =========================
    # LAYOUT
    # =========================
    fig.update_layout(
        template="plotly_dark",
        height=500,

        title=dict(
            text=title,
            x=0.5,
            font=dict(size=18, color="#ef4444")
        ),

        xaxis=dict(
            title="OIIP",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),

        yaxis=dict(
            title="Probability Density",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),

        legend=dict(
            orientation="v",
            y=0.98,
            x=0.98,
            xanchor="right",
            yanchor="top",
            bgcolor="rgba(0,0,0,0.4)",
            bordercolor="rgba(255,255,255,0.1)",
            borderwidth=1
        ),

        margin=dict(l=40, r=40, t=60, b=40),
        bargap=0.05
    )

    return fig


# =========================================================
# OVERLAY HISTOGRAM
# =========================================================
def plot_overlay_histogram(df_all, column="oiip", title=None):

    fig = go.Figure()

    scenarios = sorted(df_all["scenario"].dropna().unique())

    colors = [
        "#22d3ee", "#f97316", "#22c55e",
        "#eab308", "#a855f7", "#ef4444"
    ]

    for i, sc in enumerate(scenarios):

        df_sc = df_all[df_all["scenario"] == sc]

        # =========================
        # SAFE DATA
        # =========================
        data = _clean_numeric_series(df_sc[column])

        # skip empty
        if len(data) == 0:
            continue

        p = compute_percentiles(data)

        color = colors[i % len(colors)]

        # =========================
        # HISTOGRAM
        # =========================
        fig.add_trace(go.Histogram(
            x=data,
            name=f"{sc}",
            opacity=0.35,
            nbinsx=50,
            histnorm="probability density",
            marker=dict(
                color=color,
                line=dict(width=1, color=color)
            ),
            hovertemplate=(
                f"<b>{sc}</b><br>"
                f"{column.upper()}: %{{x}}<br>"
                "Density: %{y:.3f}<extra></extra>"
            )
        ))

        # =========================
        # KDE (SAFE)
        # =========================
        if len(data) >= 2:

            try:

                if np.std(data) > 0:

                    kde = gaussian_kde(data)

                    x_min = data.min()
                    x_max = data.max()

                    if x_min == x_max:
                        x_min -= 1
                        x_max += 1

                    x_range = np.linspace(x_min, x_max, 200)
                    y_kde = kde(x_range)

                    fig.add_trace(go.Scatter(
                        x=x_range,
                        y=y_kde,
                        mode="lines",
                        line=dict(color=color, width=2),
                        name=f"{sc} density",
                        showlegend=False
                    ))

            except Exception:
                pass

        # =========================
        # PERCENTILE LINES
        # =========================
        for label, val, dash in [
            ("P10", p.get("P10", np.nan), "dash"),
            ("P50", p.get("P50", np.nan), "solid"),
            ("P90", p.get("P90", np.nan), "dash")
        ]:

            if np.isfinite(val):

                fig.add_vline(
                    x=val,
                    line_dash=dash,
                    line_color=color,
                    opacity=0.8,
                    annotation_text=f"{sc} {label}",
                    annotation_position="top",
                    annotation_font=dict(size=10, color=color)
                )

    # =========================
    # LAYOUT
    # =========================
    fig.update_layout(
        barmode="overlay",
        template="plotly_dark",
        height=500,

        title=dict(
            text=title or "Overlay OIIP Distribution",
            x=0.5,
            font=dict(size=18, color="#ef4444")
        ),

        xaxis=dict(
            title="OIIP",
            title_font=dict(size=14),
            tickfont=dict(size=12),
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),

        yaxis=dict(
            title="Probability Density",
            title_font=dict(size=14),
            tickfont=dict(size=12),
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),

        legend=dict(
            orientation="v",
            y=0.98,
            x=0.98,
            xanchor="right",
            yanchor="top",
            bgcolor="rgba(0,0,0,0.4)",
            bordercolor="rgba(255,255,255,0.1)",
            borderwidth=1
        ),

        margin=dict(l=40, r=40, t=60, b=40)
    )

    return fig

def plot_recoverable_box(df):

    fig = go.Figure()

    def safe_series(col):
        if col not in df.columns:
            return np.array([])
        return np.asarray(df[col]).astype(float)

    oil = safe_series("recoverable_oil")
    gas = safe_series("recoverable_gas")
    total = safe_series("recoverable_total")

    # =========================
    # EMPTY SAFETY
    # =========================
    if len(oil) == 0 and len(gas) == 0 and len(total) == 0:

        fig.update_layout(
            template="plotly_dark",
            height=500,
            title=dict(
                text="Recoverable Distribution<br><sup>No valid data</sup>",
                x=0.5,
                font=dict(size=18, color="#ef4444")
            )
        )
        return fig

    # =========================
    # BOX TRACES
    # =========================
    fig.add_trace(go.Box(
        y=oil,
        name="Oil Recovery",
        marker_color="#22d3ee"
    ))

    fig.add_trace(go.Box(
        y=gas,
        name="Gas Recovery",
        marker_color="#f97316"
    ))

    fig.add_trace(go.Box(
        y=total,
        name="Total Recovery",
        marker_color="#a855f7"
    ))

    # =========================
    # LAYOUT
    # =========================
    fig.update_layout(
        template="plotly_dark",
        height=500,
        title=dict(
            text="Recoverable Resources Distribution",
            x=0.5,
            font=dict(size=18, color="#ef4444")
        ),
        yaxis=dict(
            title="Recoverable Volume",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),
        legend=dict(
            orientation="h",
            y=1.02,
            x=0.5,
            xanchor="center"
        )
    )

    return fig

def plot_inplace_distribution(df):

    fig = go.Figure()

    def safe(col):
        if col not in df.columns:
            return np.array([])
        return np.asarray(df[col]).astype(float)

    oiip = safe("oiip")
    giip = safe("giip")

    # =========================
    # EMPTY SAFETY
    # =========================
    if len(oiip) == 0 and len(giip) == 0:

        fig.update_layout(
            template="plotly_dark",
            height=500,
            title=dict(
                text="Inplace Distribution<br><sup>No valid data</sup>",
                x=0.5,
                font=dict(size=18, color="#ef4444")
            )
        )
        return fig

    # =========================
    # HISTOGRAMS
    # =========================
    fig.add_trace(go.Histogram(
        x=oiip,
        name="OIIP",
        opacity=0.6,
        marker_color="#22d3ee"
    ))

    fig.add_trace(go.Histogram(
        x=giip,
        name="GIIP",
        opacity=0.6,
        marker_color="#f97316"
    ))

    # =========================
    # LAYOUT
    # =========================
    fig.update_layout(
        barmode="overlay",
        template="plotly_dark",
        height=500,
        title=dict(
            text="Inplace Volume Distribution (OIIP vs GIIP)",
            x=0.5,
            font=dict(size=18, color="#ef4444")
        ),
        xaxis=dict(
            title="Volume",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),
        yaxis=dict(
            title="Probability Density",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),
        legend=dict(
            orientation="h",
            y=1.02,
            x=0.5,
            xanchor="center"
        )
    )

    return fig

def plot_qi_distribution(df):

    fig = go.Figure()

    def safe(col):
        if col not in df.columns:
            return np.array([])
        return np.asarray(df[col]).astype(float)

    qi_oil = safe("qi_oil")
    qi_gas = safe("qi_gas")
    qi_total = safe("qi_total")

    # =========================
    # EMPTY SAFETY
    # =========================
    if len(qi_oil) == 0 and len(qi_gas) == 0 and len(qi_total) == 0:

        fig.update_layout(
            template="plotly_dark",
            height=500,
            title=dict(
                text="QI Distribution<br><sup>No valid data</sup>",
                x=0.5,
                font=dict(size=18, color="#ef4444")
            )
        )
        return fig

    # =========================
    # HISTOGRAMS
    # =========================
    fig.add_trace(go.Histogram(
        x=qi_oil,
        name="QI Oil",
        opacity=0.5,
        marker_color="#22d3ee"
    ))

    fig.add_trace(go.Histogram(
        x=qi_gas,
        name="QI Gas",
        opacity=0.5,
        marker_color="#f97316"
    ))

    fig.add_trace(go.Histogram(
        x=qi_total,
        name="QI Total",
        opacity=0.5,
        marker_color="#a855f7"
    ))

    # =========================
    # LAYOUT
    # =========================
    fig.update_layout(
        barmode="overlay",
        template="plotly_dark",
        height=500,
        title=dict(
            text="Productivity Index (QI) Distribution",
            x=0.5,
            font=dict(size=18, color="#ef4444")
        ),
        xaxis=dict(
            title="QI",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),
        yaxis=dict(
            title="Probability Density",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)"
        ),
        legend=dict(
            orientation="h",
            y=1.02,
            x=0.5,
            xanchor="center"
        )
    )

    return fig