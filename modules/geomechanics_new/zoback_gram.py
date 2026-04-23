import numpy as np
import matplotlib.pyplot as plt


def plot_zoback_gram(
    Sv=11000,        # vertical stress
    Pp=4400,         # pore pressure
    Pm=5900,         # mud pressure
    C0=14000,        # UCS
    Wbo=0,           # breakout width (deg)
    sh_ratio=0.6,    # Shmin/Sv (empirical)
    alpha=3.1,       # SHmax multiplier (empirical)
    unit="psi",
    show_tensile=True,
    show_breakout=True
):
    """
    Standalone Zoback-gram (empirical / testing only)

    All inputs MUST be in the same unit (psi or MPa).
    No dependency on logs or rock properties.
    """

    # ==================================================
    # EMPIRICAL STRESS LIMITS (Zoback-style)
    # ==================================================
    Sh = sh_ratio * Sv
    SH = alpha * (Sv - Pp) + Pp

    # Axes
    x = np.arange(0, SH * 1.2, SH / 500)
    y = x.copy()

    fig, ax = plt.subplots(figsize=(5,5), dpi=110)

    # ==================================================
    # Sv line & stress point
    # ==================================================
    p_svline, = plt.plot(x, y, color="green", linewidth=1.5)
    p_svpoint, = plt.plot(Sv, Sv, "o", color="black", markersize=6)

    # ==================================================
    # STRESS POLYGONS
    # ==================================================

    # Normal Faulting
    nf_x = [Sh, Sh, Sv, Sh]
    nf_y = [Sh, Sv, Sv, Sh]
    p_nf, = plt.plot(nf_x, nf_y, color="blue", linewidth=2)

    # Strike Slip
    ss_x = [Sh, Sv, Sv, Sh]
    ss_y = [Sv, Sv, SH, Sv]
    p_ss, = plt.plot(ss_x, ss_y, color="red", linewidth=2)

    # Reverse Faulting
    rf_x = [Sv, Sv, SH, Sv]
    rf_y = [Sv, SH, SH, Sv]
    p_rf, = plt.plot(rf_x, rf_y, color="black", linewidth=2)

    legend_items = [p_svline, p_svpoint, p_nf, p_ss, p_rf]
    legend_labels = [
        "Sv line",
        "Stress point (Sv)",
        "Normal Faulting (NF)",
        "Strike-Slip (SS)",
        "Reverse Faulting (RF)",
    ]

    # ==================================================
    # TENSILE FRACTURE LINE
    # ==================================================
    if show_tensile:
        SH_tensile = (3 * x) - ((2 * Pp) + (Pm - Pp))
        p_tensile, = plt.plot(x, SH_tensile, "--", color="purple", linewidth=1.5)
        legend_items.append(p_tensile)
        legend_labels.append("Tensile fracture")

    # ==================================================
    # WELLBORE BREAKOUT LINE
    # ==================================================
    if show_breakout:
        cos_term = np.cos(np.deg2rad(180 - Wbo))
        SH_breakout = (
            C0 + (2 * Pp) + (Pm - Pp) - (x * (1 + 2 * cos_term))
        ) / (1 - 2 * cos_term)

        p_breakout, = plt.plot(x, SH_breakout, "--", color="orange", linewidth=1.5)
        legend_items.append(p_breakout)
        legend_labels.append("Wellbore breakout")

    # ==================================================
    # FIGURE SETTINGS
    # ==================================================
    ax.legend(legend_items, legend_labels,fontsize=5, loc="upper left")
    ax.set_title("Zoback Stress Polygon")
    ax.set_xlabel(f"Shmin ({unit})")
    ax.set_ylabel(f"SHmax ({unit})")

    ax.set_xlim(0, SH * 1.2)
    ax.set_ylim(0, SH * 1.2)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(alpha=0.2)

    return fig