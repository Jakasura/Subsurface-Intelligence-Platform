import numpy as np
import plotly.graph_objects as go


def mohr_coulomb(
    sigma1=11000,
    sigma2=8500,
    sigma3=6000,
    cohesion=3000,
    friction_angle=30,
    unit="psi",
    n_points=180,
    theme="dark"
):
    phi = np.deg2rad(friction_angle)
    angles = np.linspace(0, np.pi, n_points)

    template = "plotly_dark" if theme == "dark" else "plotly_white"

    # --------------------------------------------------
    # Circle function
    # --------------------------------------------------
    def circle(sigA, sigB):
        center = 0.5 * (sigA + sigB)
        radius = 0.5 * (sigA - sigB)
        sigma_n = center + radius * np.cos(angles)
        tau = radius * np.sin(angles)
        return sigma_n, tau, center, radius

    sigma13, tau13, center13, radius13 = circle(sigma1, sigma3)
    sigma12, tau12, center12, radius12 = circle(sigma1, sigma2)
    sigma23, tau23, center23, radius23 = circle(sigma2, sigma3)

    # Envelope
    sigma_env = np.linspace(0, sigma1 * 1.3, 200)
    tau_env = cohesion + sigma_env * np.tan(phi)

    fig = go.Figure()

    # --------------------------------------------------
    # Mohr Circles
    # --------------------------------------------------
    fig.add_trace(go.Scatter(
        x=sigma13, y=tau13,
        mode='lines',
        name="σ1 - σ3",
        line=dict(color="#3B82F6", width=3)
    ))

    fig.add_trace(go.Scatter(
        x=sigma12, y=tau12,
        mode='lines',
        name="σ1 - σ2",
        line=dict(color="#F59E0B", width=2)
    ))

    fig.add_trace(go.Scatter(
        x=sigma23, y=tau23,
        mode='lines',
        name="σ2 - σ3",
        line=dict(color="#10B981", width=2)
    ))

    # --------------------------------------------------
    # Failure Envelope
    # --------------------------------------------------
    fig.add_trace(go.Scatter(
        x=sigma_env, y=tau_env,
        mode='lines',
        name="Failure Envelope",
        line=dict(color="#EF4444", dash="dash", width=2)
    ))

    # --------------------------------------------------
    # Centers
    # --------------------------------------------------
    fig.add_trace(go.Scatter(
        x=[center13, center12, center23],
        y=[0, 0, 0],
        mode='markers',
        name="Centers",
        marker=dict(color="white", size=6)
    ))

    # --------------------------------------------------
    # FAILURE CHECK (same logic)
    # --------------------------------------------------
    tau_max = radius13
    tau_allowed = cohesion + center13 * np.tan(phi)
    failure = tau_max >= tau_allowed

    status_text = "FAILURE" if failure else "STABLE"
    status_color = "red" if failure else "lime"

    # --------------------------------------------------
    # LAYOUT
    # --------------------------------------------------
    fig.update_layout(
        template=template,
        title=dict(
            text=f"Mohr-Coulomb Failure Diagram<br><sup>{status_text}</sup>",
            x=0.5,
            xanchor="center"
        ),
        xaxis_title=f"Normal Stress σn ({unit})",
        yaxis_title=f"Shear Stress τ ({unit})",
        xaxis=dict(range=[0, 20000]),
        yaxis=dict(range=[0, 12000]),
        height=600,
        width=750,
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

    return fig, failure