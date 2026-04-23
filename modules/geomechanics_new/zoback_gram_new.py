import numpy as np
import matplotlib.pyplot as plt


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
    theme="dark"   # 🔥 NEW
):
    """
    Zoback-gram with dashboard theme support
    """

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

    # ==========================================
    # STRESS CALC
    # ==========================================
    Sh = sh_ratio * Sv
    SH = alpha * (Sv - Pp) + Pp

    x = np.linspace(0, SH * 1.2, 500)
    y = x.copy()

    fig, ax = plt.subplots(figsize=(5,5), dpi=110)

    # 🎨 APPLY BACKGROUND
    fig.patch.set_facecolor(fig_bg)
    ax.set_facecolor(ax_bg)

    # ==========================================
    # MAIN LINES
    # ==========================================
    p_svline, = ax.plot(x, y, color="#00FF9C", linewidth=1.5)


    # Normal Faulting
    p_nf, = ax.plot([Sh, Sh, Sv, Sh], [Sh, Sv, Sv, Sh],
                    color="#00BFFF", linewidth=2)

    # Strike Slip
    p_ss, = ax.plot([Sh, Sv, Sv, Sh], [Sv, Sv, SH, Sv],
                    color="#FF4C4C", linewidth=2)

    # Reverse Faulting
    p_rf, = ax.plot([Sv, Sv, SH, Sv], [Sv, SH, SH, Sv],
                    color="#AAAAAA", linewidth=2)
    p_svpoint, = ax.plot(Sv, Sv, "o", color="white", markersize=6)
    legend_items = [p_svline, p_svpoint, p_nf, p_ss, p_rf]
    legend_labels = [
        "Sv line", "Stress point",
        "Normal Faulting", "Strike-Slip", "Reverse Faulting"
    ]

    # ==========================================
    # TENSILE
    # ==========================================
    if show_tensile:
        SH_tensile = (3 * x) - ((2 * Pp) + (Pm - Pp))
        p_tensile, = ax.plot(x, SH_tensile, "--",
                             color="#C084FC", linewidth=1.5)
        legend_items.append(p_tensile)
        legend_labels.append("Tensile")

    # ==========================================
    # BREAKOUT
    # ==========================================
    if show_breakout:
        cos_term = np.cos(np.deg2rad(180 - Wbo))
        SH_breakout = (
            C0 + (2 * Pp) + (Pm - Pp) - (x * (1 + 2 * cos_term))
        ) / (1 - 2 * cos_term)

        p_breakout, = ax.plot(x, SH_breakout, "--",
                              color="#F59E0B", linewidth=1.5)
        legend_items.append(p_breakout)
        legend_labels.append("Wellbore Breakout")

    # ==========================================
    # STYLE
    # ==========================================
    ax.legend(legend_items, legend_labels,
              fontsize=6, loc="upper left",
              facecolor=ax_bg, labelcolor=text_color)

    ax.set_title("Zoback Stress Polygon", color=text_color)
    ax.set_xlabel(f"Shmin ({unit})", color=text_color)
    ax.set_ylabel(f"SHmax ({unit})", color=text_color)

    ax.tick_params(colors=text_color)

    ax.set_xlim(0, SH * 1.2)
    ax.set_ylim(0, SH * 1.2)
    ax.set_aspect("equal")

    ax.grid(color=grid_color, alpha=0.2)

    # 🔥 REMOVE FRAME (optional modern look)
    for spine in ax.spines.values():
        spine.set_visible(False)

    return fig