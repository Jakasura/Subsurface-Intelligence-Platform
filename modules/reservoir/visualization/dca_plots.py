import plotly.graph_objects as go

def build_dca_context(source, model, scenario=None, qi_mode=None):

    model_label = model.title()

    if source == "From Monte Carlo":
        return f"{model_label} | From Monte Carlo | {scenario} | {qi_mode}"
    
    return f"{model_label} | Manual"

def plot_dca_rate(t, rate, model="exponential", source="Manual", scenario=None, qi_mode=None):

    context = build_dca_context(source, model, scenario, qi_mode)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=t,
        y=rate,
        mode="lines",
        line=dict(color="#22d3ee", width=2),
        name="Rate"
    ))

    fig.update_layout(
        title=dict(
            text=f"Production Rate - {context}",
            x=0.5,
            xanchor="center",
            font=dict(size=16, color="#ef4444")
        ),

        xaxis=dict(
            title=dict(
                text="Time (years)",
                font=dict(size=14, color="white")
            ),
            showgrid=True,
            tickfont=dict(size=14, color="white"),
            gridcolor="rgba(255,255,255,0.05)"
        ),

        yaxis=dict(
            title=dict(
                text="Rate (bbl/day)",
                font=dict(size=14, color="white")
            ),
            showgrid=True,
            tickfont=dict(size=14, color="white"),
            gridcolor="rgba(255,255,255,0.05)"
        ),

        height=550,
        width=750,
        margin=dict(l=40, r=20, t=50, b=40),
        template="plotly_dark"
    )

    return fig

def plot_dca_cum(t, cum, model="exponential", source="Manual", scenario=None, qi_mode=None):

    context = build_dca_context(source, model, scenario, qi_mode)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=t,
        y=cum,
        mode="lines",
        line=dict(color="#f97316", width=2),
        name="Cumulative"
    ))

    fig.update_layout(
        title=dict(
            text=f"Cumulative Production - {context}",
            x=0.5,
            xanchor="center",
            font=dict(size=16, color="#ef4444")
        ),

        xaxis=dict(
            title=dict(
                text="Time (years)",
                font=dict(size=14, color="white")
            ),
            showgrid=True,
            tickfont=dict(size=14, color="white"),
            gridcolor="rgba(255,255,255,0.05)"
        ),

        yaxis=dict(
            title=dict(
                text="Cumulative (bbl)",
                font=dict(size=14, color="white")
            ),
            showgrid=True,
            tickfont=dict(size=14, color="white"),
            gridcolor="rgba(255,255,255,0.05)"
        ),

        height=550,
        width=750,
        margin=dict(l=40, r=20, t=50, b=40),
        template="plotly_dark"
    )

    return fig