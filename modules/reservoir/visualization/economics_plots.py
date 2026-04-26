import numpy as np
import plotly.graph_objects as go

def plot_cashflow(
    t,
    cashflow,
    payout_time=None,
    time_mode="Match DCA",
    capex=None,
    capex_labels=None
):

    import numpy as np
    import plotly.graph_objects as go

    # =========================
    # DEFAULT CAPEX
    # =========================
    if capex is None:
        capex = np.zeros_like(cashflow)

    cumulative = np.cumsum(cashflow)

    fig = go.Figure()

    # =========================
    # POSITIVE / NEGATIVE BARS
    # =========================
    pos = np.where(cashflow >= 0, cashflow, 0)
    neg = np.where(cashflow < 0, cashflow, 0)

    fig.add_trace(go.Bar(
        x=t,
        y=pos,
        name="Positive Cashflow",
        marker_color="#22c55e",
        opacity=0.85,
        hovertemplate=(
            "<b>Time:</b> %{x:.2f} yr<br>"
            "<b>Positive CF:</b> $%{y:,.0f}<extra></extra>"
        )
    ))

    fig.add_trace(go.Bar(
        x=t,
        y=neg,
        name="Negative Cashflow",
        marker_color="#ef4444",
        opacity=0.85,
        hovertemplate=(
            "<b>Time:</b> %{x:.2f} yr<br>"
            "<b>Negative CF:</b> $%{y:,.0f}<extra></extra>"
        )
    ))

    # =========================
    # CAPEX OVERLAY
    # =========================
    if capex_labels is None:
        capex_labels = [""] * len(t)

    fig.add_trace(go.Bar(
        x=t,
        y=-capex,
        name="CAPEX",
        marker_color="#f59e0b",
        opacity=0.9,
        customdata=np.stack([capex, np.array(capex_labels)], axis=-1),
        hovertemplate=(
            "<b>Time:</b> %{x:.2f} yr<br>"
            "<b>CAPEX:</b> $%{customdata[0]:,.0f}<br>"
            "<b>Event:</b> %{customdata[1]}<extra></extra>"
        )
    ))

    # =========================
    # CUMULATIVE LINE
    # =========================
    fig.add_trace(go.Scatter(
        x=t,
        y=cumulative,
        mode="lines",
        line=dict(
            color="#38bdf8",
            width=3
        ),
        name="Cumulative Cashflow",
        hovertemplate=(
            "<b>Time:</b> %{x:.2f} yr<br>"
            "<b>Cumulative:</b> $%{y:,.0f}<extra></extra>"
        )
    ))

    # =========================
    # BREAK-EVEN MARKER
    # =========================
    breakeven_idx = np.where(cumulative >= 0)[0]

    if len(breakeven_idx) > 0:
        idx_be = breakeven_idx[0]

        fig.add_trace(go.Scatter(
            x=[t[idx_be]],
            y=[cumulative[idx_be]],
            mode="markers",
            marker=dict(
                size=10,
                symbol="diamond",
                color="yellow",
                line=dict(color="white", width=1)
            ),
            name="Break-even",
            hovertemplate=(
                "<b>Break-even</b><br>"
                "<b>Time:</b> %{x:.2f} yr<br>"
                "<b>Cumulative:</b> $%{y:,.0f}<extra></extra>"
            )
        ))

    # =========================
    # ZERO LINE
    # =========================
    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="white",
        opacity=0.5
    )

    # =========================
    # PAYOUT LINE
    # =========================
    if payout_time is not None:
        fig.add_vline(
            x=payout_time,
            line_dash="dash",
            line_color="yellow",
            annotation_text=f"Payout: {payout_time:.2f} yr",
            annotation_position="top"
        )

    # =========================
    # SUMMARY BOX
    # =========================
    fig.add_annotation(
        xref="paper",
        yref="paper",
        x=0.99,
        y=0.98,
        text=(
            f"Final Cum CF: ${cumulative[-1]:,.0f}<br>"
            f"Peak CF: ${np.max(cashflow):,.0f}<br>"
            f"Min CF: ${np.min(cashflow):,.0f}"
        ),
        showarrow=False,
        align="right",
        font=dict(size=11, color="#d1d5db"),
        bgcolor="rgba(17,24,39,0.75)",
        bordercolor="rgba(255,255,255,0.1)",
        borderwidth=1
    )

    # =========================
    # LAYOUT
    # =========================
    fig.update_layout(
        title=dict(
            text=f"Cashflow & Cumulative Analysis ({time_mode})",
            x=0.5,
            xanchor="center",
            font=dict(
                size=16,
                color="#ef4444",
                family="Arial"
            )
        ),

        height=600,
        width=750,
        template="plotly_dark",

        # preserve all stacked bars
        barmode="overlay",

        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        ),

        hovermode="x unified",

        margin=dict(
            l=40,
            r=40,
            t=80,
            b=40
        ),

        xaxis_rangeslider_visible=False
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
        gridcolor="rgba(255,255,255,0.05)",
        zeroline=False
    )

    fig.update_yaxes(
        title=dict(
            text="Cashflow ($)",
            font=dict(size=14, color="#9ca3af")
        ),
        tickfont=dict(size=14, color="#d1d5db"),
        showgrid=True,
        gridcolor="rgba(255,255,255,0.05)",
        zeroline=False,
        tickformat=",.0f"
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