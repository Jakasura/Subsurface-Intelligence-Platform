import plotly.graph_objects as go

import plotly.graph_objects as go
import numpy as np
from scipy.stats import gaussian_kde

def plot_histogram(df, percentiles, scenario_name=None, column="oiip"):

    title = f"{column.upper()} Distribution"
    if scenario_name:
        title += f" - {scenario_name}"

    data = df[column]

    fig = go.Figure()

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
    # KDE (SMOOTH LINE)
    # =========================
    kde = gaussian_kde(data)
    x_range = np.linspace(data.min(), data.max(), 200)
    y_kde = kde(x_range)

    fig.add_trace(go.Scatter(
        x=x_range,
        y=y_kde,
        mode="lines",
        line=dict(color="#f97316", width=3),
        name="Density"
    ))

    # =========================
    # PERCENTILE LINES
    # =========================
    p10 = percentiles["P10"]
    p50 = percentiles["P50"]
    p90 = percentiles["P90"]

    fig.add_vline(
        x=p10,
        line_dash="dash",
        line_color="#16def9",
        annotation_text=f"P10<br>{p10:,.0f}",
        annotation_position="top left",
        annotation_font=dict(size=14, color="#16def9")
    )

    fig.add_vline(
        x=p50,
        line_dash="solid",
        line_color="#ff0000",
        line_width=3,
        annotation_text=f"P50<br>{p50:,.0f}",
        annotation_position="top",
        annotation_font=dict(size=14, color="#ff0000")
    )

    fig.add_vline(
        x=p90,
        line_dash="dash",
        line_color="#16def9",
        annotation_text=f"P90<br>{p90:,.0f}",
        annotation_position="top right",
        annotation_font=dict(size=14, color="#16def9")
    )

    # =========================
    # STATS BOX
    # =========================
    mean = data.mean()
    std = data.std()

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
            # text="OIIP Distribution",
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
            orientation="v",     # 🔥 vertical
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


import numpy as np
from modules.reservoir.core.uncertainty import compute_percentiles

def plot_overlay_histogram(df_all, column="oiip", title=None):

    fig = go.Figure()

    scenarios = sorted(df_all["scenario"].unique())

    colors = [
        "#22d3ee", "#f97316", "#22c55e",
        "#eab308", "#a855f7", "#ef4444"
    ]

    for i, sc in enumerate(scenarios):

        df_sc = df_all[df_all["scenario"] == sc]
        p = compute_percentiles(df_sc[column])

        color = colors[i % len(colors)]

        # =========================
        # HISTOGRAM
        # =========================
        fig.add_trace(go.Histogram(
            x=df_sc[column],
            name=f"{sc}",
            opacity=0.35,
            nbinsx=50,
            histnorm="probability density",   # 🔥 penting
            marker=dict(
                color=color,
                line=dict(width=1, color=color)  # 🔥 outline
            ),
            hovertemplate=(
                f"<b>{sc}</b><br>"
                f"{column.upper()}: %{{x}}<br>"
                "Density: %{y:.3f}<extra></extra>"
            )
        ))

        # =========================
        # KDE (SMOOTH LINE)
        # =========================
        from scipy.stats import gaussian_kde

        kde = gaussian_kde(df_sc[column])
        x_range = np.linspace(df_sc[column].min(), df_sc[column].max(), 200)
        y_kde = kde(x_range)

        fig.add_trace(go.Scatter(
            x=x_range,
            y=y_kde,
            mode="lines",
            line=dict(color=color, width=2),
            name=f"{sc} density",
            showlegend=False
        ))

        # =========================
        # PERCENTILE LINES
        # =========================
        for label, val, dash in [
            ("P10", p["P10"], "dash"),
            ("P50", p["P50"], "solid"),
            ("P90", p["P90"], "dash")
        ]:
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
            text="Overlay OIIP Distribution",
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
            orientation="v",     # 🔥 vertical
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