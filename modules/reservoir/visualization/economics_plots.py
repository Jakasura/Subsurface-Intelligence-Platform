import numpy as np
import plotly.graph_objects as go

def plot_cashflow(t, cashflow, payout_time=None, time_mode="Match DCA"):

    cumulative = np.cumsum(cashflow)

    fig = go.Figure()

    # =========================
    # LINE
    # =========================
    fig.add_trace(go.Scatter(
        x=t,
        y=cumulative,
        mode="lines",
        line=dict(color="#22c55e", width=2),
        name="Cumulative Cashflow"
    ))

    # =========================
    # LAYOUT & STYLE
    # =========================
    fig.update_layout(

        # 🔥 TITLE CENTER + STYLE
        title=dict(
            text=f"Cashflow & Cumulative Analysis ({time_mode})",
            x=0.5,  # 👈 CENTER
            xanchor="center",
            font=dict(
                size=16,
                color="#ef4444",
                family="Arial"
            )
        ),

        # 🔥 SIZE
        height=600,
        width=750,

        # 🔥 BACKGROUND
        template="plotly_dark",

        margin=dict(l=40, r=40, t=60, b=40),
    )

    # =========================
    # AXIS STYLE
    # =========================
    fig.update_xaxes(
        title=dict(
            text="Time Years",
            font=dict(size=14, color="#9ca3af")
        ),
        tickfont=dict(size=14, color="#d1d5db"),
        showgrid=True,
        gridcolor="rgba(255,255,255,0.05)"
    )

    fig.update_yaxes(
        title=dict(
            text="Cashflow ($)",
            font=dict(size=14, color="#9ca3af")
        ),
        tickfont=dict(size=14, color="#d1d5db"),
        showgrid=True,
        gridcolor="rgba(255,255,255,0.05)"
    )

    pos = np.where(cashflow >= 0, cashflow, 0)
    neg = np.where(cashflow < 0, cashflow, 0)

    fig.add_trace(go.Bar(
        x=t,
        y=pos,
        name="Positive Cashflow",
        marker_color="#22c55e"
    ))

    fig.add_trace(go.Bar(
        x=t,
        y=neg,
        name="Negative Cashflow",
        marker_color="#ef4444"
    ))

    # =========================
    # ZERO LINE
    # =========================
    fig.add_hline(y=0, line_dash="dash", line_color="white")

    # =========================
    # PAYOUT LINE
    # =========================
    if payout_time is not None:
        fig.add_vline(
            x=payout_time,
            line_dash="dash",
            line_color="yellow",
            annotation_text="Payout"
        )

    return fig


import numpy as np
import plotly.graph_objects as go


def plot_price_sensitivity(prices, npvs, title="NPV Sensitivity to Oil Price", time_mode="Match DCA"):
    """
    Plot NPV vs Oil Price sensitivity curve
    """

    fig = go.Figure()

    # =========================
    # LINE + MARKERS
    # =========================
    fig.add_trace(go.Scatter(
        x=prices,
        y=npvs,
        mode="lines+markers",
        line=dict(color="#3b82f6", width=2),
        marker=dict(size=6),
        name="NPV"
    ))

    # =========================
    # ZERO REFERENCE
    # =========================
    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="white"
    )

    # =========================
    # LAYOUT
    # =========================
    fig.update_layout(
        title=dict(
            text=title,
            x=0.5,
            xanchor="center",
            font=dict(size=16, color="#facc15")
        ),
        template="plotly_dark",
        height=500,
        width=750,
        margin=dict(l=40, r=40, t=60, b=40),
        xaxis_title="Oil Price ($/bbl)",
        yaxis_title="NPV ($)"
    )

    fig.update_xaxes(showgrid=True, gridcolor="rgba(255,255,255,0.05)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.05)")

    return fig