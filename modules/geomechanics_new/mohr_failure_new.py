import numpy as np
import matplotlib.pyplot as plt


def mohr_coulomb(
    sigma1=11000,
    sigma2=8500,
    sigma3=6000,
    cohesion=3000,
    friction_angle=30,
    unit="psi",
    n_points=180,
    theme="dark"   # 🔥 NEW
):
    phi = np.deg2rad(friction_angle)
    angles = np.linspace(0, np.pi, n_points)

    # ==========================================
    # 🎨 THEME CONFIG
    # ==========================================
    if theme == "dark":
        fig_bg = "#0E1117"
        ax_bg = "#0E1117"
        grid_color = "white"
        text_color = "white"
    elif theme == "light":
        fig_bg = "white"
        ax_bg = "white"
        grid_color = "black"
        text_color = "black"
    elif theme == "transparent":
        fig_bg = "none"
        ax_bg = "none"
        grid_color = "gray"
        text_color = "white"
    else:
        fig_bg = "white"
        ax_bg = "white"
        grid_color = "black"
        text_color = "black"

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

    # --------------------------------------------------
    # Plot
    # --------------------------------------------------
    fig, ax = plt.subplots(figsize=(5, 5), dpi=110)

    # 🎨 Apply background
    fig.patch.set_facecolor(fig_bg)
    ax.set_facecolor(ax_bg)

    # Circles
    ax.plot(sigma13, tau13, linewidth=2.5, color="#3B82F6", label="σ1 - σ3")
    ax.plot(sigma12, tau12, linewidth=2, color="#F59E0B", label="σ1 - σ2")
    ax.plot(sigma23, tau23, linewidth=2, color="#10B981", label="σ2 - σ3")

    # Envelope
    ax.plot(sigma_env, tau_env, "--", linewidth=2,
            color="#EF4444", label="Failure Envelope")

    # Centers
    ax.scatter(center13, 0, color="white", s=25, zorder=3)
    ax.scatter(center12, 0, color="white", s=20, zorder=3)
    ax.scatter(center23, 0, color="white", s=20, zorder=3)

    # ==========================================
    # STYLE
    # ==========================================
    ax.set_xlabel(f"Normal Stress σn ({unit})", fontsize=10, color=text_color)
    ax.set_ylabel(f"Shear Stress τ ({unit})", fontsize=10, color=text_color)
    ax.set_title("Mohr-Coulomb Failure Diagram",
                 fontsize=11, weight="bold", color=text_color)

    ax.tick_params(colors=text_color)

    ax.grid(color=grid_color, alpha=0.2)

    ax.legend(fontsize=6,
              facecolor=ax_bg,
              labelcolor=text_color)

    ax.set_aspect("equal", adjustable="box")

    # ==========================================
    # FIXED FRAME (unchanged)
    # ==========================================
    max_sigma = 20000
    max_tau = 12000
    ax.set_xlim(0, max_sigma)
    ax.set_ylim(0, max_tau)

    # 🔥 Clean look
    for spine in ax.spines.values():
        spine.set_visible(False)

    # ==========================================
    # FAILURE CHECK (unchanged logic)
    # ==========================================
    tau_max = radius13
    tau_allowed = cohesion + center13 * np.tan(phi)
    failure = tau_max >= tau_allowed

    return fig, failure