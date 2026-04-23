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
):
    phi = np.deg2rad(friction_angle)
    angles = np.linspace(0, np.pi, n_points)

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

    ax.plot(sigma13, tau13, linewidth=2.5, color="royalblue", label="σ1 - σ3")
    ax.plot(sigma12, tau12, linewidth=2, color="orange", label="σ1 - σ2")
    ax.plot(sigma23, tau23, linewidth=2, color="green", label="σ2 - σ3")
    ax.plot(sigma_env, tau_env, "--", linewidth=2, color="crimson", label="Failure Envelope")

    # Centers
    ax.scatter(center13, 0, color="black", s=20)
    ax.scatter(center12, 0, color="black", s=15)
    ax.scatter(center23, 0, color="black", s=15)

    # Formatting
    ax.set_xlabel(f"Normal Stress σn ({unit})", fontsize=10)
    ax.set_ylabel(f"Shear Stress τ ({unit})", fontsize=10)
    ax.set_title("Mohr-Coulomb Failure Diagram", fontsize=11, weight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=6)
    ax.set_aspect("equal", adjustable="box")

    # --------------------------------------------------
    # FIXED FRAME
    # --------------------------------------------------
    max_sigma = 20000  # sumbu X tetap 0 → 15k psi
    max_tau = 12000     # sumbu Y tetap 0 → 8k psi
    ax.set_xlim(0, max_sigma)
    ax.set_ylim(0, max_tau)

    # Failure check (use largest circle)
    tau_max = radius13
    tau_allowed = cohesion + center13 * np.tan(phi)
    failure = tau_max >= tau_allowed

    return fig, failure
