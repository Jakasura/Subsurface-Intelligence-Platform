import numpy as np
import plotly.graph_objects as go


def plot_zoback_gram(
    Sv=11000,
    Pp=4400,
    Pm=5900,
    C0=14000,
    Wbo=0,
    sh_ratio=0.6,
    alpha=3.1,
    unit="psi",
    show_tensile=True,
    show_breakout=True,
    theme="dark"
):
    # ==========================================
    # THEME
    # ==========================================
    template = "plotly_dark" if theme == "dark" else "plotly_white"

    # ==========================================
    # STRESS CALC
    # ==========================================
    Sh = sh_ratio * Sv
    SH = alpha * (Sv - Pp) + Pp

    x = np.linspace(0, SH * 1.2, 500)

    fig = go.Figure()

    # ==========================================
    # Sv line (y = x)
    # ==========================================
    fig.add_trace(go.Scatter(
        x=x, y=x,
        mode='lines',
        name="Sv line",
        line=dict(color="#00FF9C", width=2)
    ))

    # ==========================================
    # POLYGONS
    # ==========================================

    # Normal Faulting
    fig.add_trace(go.Scatter(
        x=[Sh, Sh, Sv, Sh],
        y=[Sh, Sv, Sv, Sh],
        mode='lines',
        name="Normal Faulting",
        line=dict(color="#00BFFF", width=3)
    ))

    # Strike Slip
    fig.add_trace(go.Scatter(
        x=[Sh, Sv, Sv, Sh],
        y=[Sv, Sv, SH, Sv],
        mode='lines',
        name="Strike-Slip",
        line=dict(color="#FF4C4C", width=3)
    ))

    # Reverse Faulting
    fig.add_trace(go.Scatter(
        x=[Sv, Sv, SH, Sv],
        y=[Sv, SH, SH, Sv],
        mode='lines',
        name="Reverse Faulting",
        line=dict(color="#AAAAAA", width=3)
    ))

    # Stress point
    fig.add_trace(go.Scatter(
        x=[Sv], y=[Sv],
        mode='markers',
        name="Stress point",
        marker=dict(color="white", size=8)
    ))
    # ==========================================
    # TENSILE
    # ==========================================
    if show_tensile:
        SH_tensile = (3 * x) - ((2 * Pp) + (Pm - Pp))

        fig.add_trace(go.Scatter(
            x=x,
            y=SH_tensile,
            mode='lines',
            name="Tensile",
            line=dict(color="#C084FC", dash="dash")
        ))

    # ==========================================
    # BREAKOUT
    # ==========================================
    if show_breakout:
        cos_term = np.cos(np.deg2rad(180 - Wbo))

        SH_breakout = (
            C0 + (2 * Pp) + (Pm - Pp) - (x * (1 + 2 * cos_term))
        ) / (1 - 2 * cos_term)

        fig.add_trace(go.Scatter(
            x=x,
            y=SH_breakout,
            mode='lines',
            name="Wellbore Breakout",
            line=dict(color="#F59E0B", dash="dash")
        ))

    # ==========================================
    # LAYOUT
    # ==========================================
    fig.update_layout(
        template=template,
        # title="Zoback Stress Polygon",
        title=dict(
            text="Zoback Stress Polygon",
            x=0.5,              # center
            xanchor='center',   # anchor ke tengah
            font=dict(size=16)
        ),
        xaxis_title=f"Shmin ({unit})",
        yaxis_title=f"SHmax ({unit})",
        xaxis=dict(range=[0, SH * 1.2]),
        yaxis=dict(range=[0, SH * 1.2]),
        showlegend=True,
        height=800,
        width=700,
    )

    fig.update_layout(
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.1)"
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(255,255,255,0.1)"
        )
    )

    # Equal aspect ratio
    fig.update_yaxes(scaleanchor="x", scaleratio=1)

    return fig