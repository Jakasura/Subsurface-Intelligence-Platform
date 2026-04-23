import matplotlib.pyplot as plt

def apply_dark_theme(ax):
    fig = ax.figure

    # Background
    fig.patch.set_facecolor("#050814")
    ax.set_facecolor("#0b1220")

    # Grid
    ax.grid(True, linestyle="--", alpha=0.15, color="#9ca3af")

    # Spine
    for spine in ax.spines.values():
        spine.set_color("#1f2937")

    # Tick
    ax.tick_params(colors="#9ca3af")

    # Labels
    ax.xaxis.label.set_color("#e5e7eb")
    ax.yaxis.label.set_color("#e5e7eb")

    # Title
    ax.title.set_color("#f97316")