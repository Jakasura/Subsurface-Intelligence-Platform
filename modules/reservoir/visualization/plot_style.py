import matplotlib.pyplot as plt

def apply_style():
    plt.style.use("default")
    plt.rcParams.update({
        "figure.figsize": (8, 4.5),
        "axes.titlesize": 14,
        "axes.labelsize": 11,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.3
    })