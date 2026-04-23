import numpy as np
import plotly.graph_objects as go

def add_nd_template(fig, denfl=1.0):
    """
    Add classic Neutron–Density template (Sandstone, Limestone, Dolomite)
    to an existing Plotly figure.
    """

    lsX = np.arange(0, 0.55, 0.05)

    ssCnlX = [np.roots([0.222, 1.021, 0.039 - p])[1] for p in lsX]
    dolCnlX = [np.roots([1.40, 0.389, -0.01259 - p])[1] for p in lsX]

    densma_Ls, densma_Ss, densma_Dol = 2.71, 2.65, 2.87

    denLs = (denfl - densma_Ls) * lsX + densma_Ls
    denSs = (denfl - densma_Ss) * lsX + densma_Ss
    denDol = (denfl - densma_Dol) * lsX + densma_Dol

    fig.add_trace(go.Scatter(
        x=ssCnlX, y=denSs,
        mode="lines+markers",
        name="Sandstone",
        line=dict(color="blue", width=2)
    ))

    fig.add_trace(go.Scatter(
        x=lsX, y=denLs,
        mode="lines+markers",
        name="Limestone",
        line=dict(color="green", width=2)
    ))

    fig.add_trace(go.Scatter(
        x=dolCnlX, y=denDol,
        mode="lines+markers",
        name="Dolomite",
        line=dict(color="red", width=2)
    ))

    return fig
