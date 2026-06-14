# utils/picket_plot.py

import numpy as np
import plotly.graph_objects as go

from modules.crossplot.hover_function import build_crossplot_hover

def create_picket_plot(
    df,
    config,
    porosity_col,
    rt_col,
    rw=0.05,
    m=2.0,
    n=2.0,
    sw_lines=[1.0, 0.8, 0.6],
    x_range=None,
    y_range=None,
    show_grid=True,
    title="Pickett Plot",
    x_scale="log",
    y_scale="log",
    color_by=None,
    colormap="colormap"
):
    """
    Create a Pickett plot (Porosity vs Resistivity) with log-log scales and Sw lines.

    Parameters:
    - df: pandas DataFrame with log curves
    - porosity_col: column name for porosity (Y-axis)
    - rt_col: column name for resistivity (X-axis)
    - rw: Formation water resistivity (ohm·m)
    - m: Cementation exponent
    - n: Saturation exponent
    - sw_lines: list of water saturation values to plot (0-1)
    - x_range, y_range: optional axis ranges
    - show_grid: boolean to show grid
    - title: plot title
    - x_scale, y_scale: "linear" or "log"
    - color_by: column name for coloring points
    - colormap: plotly colorscale

    Returns:
    - fig: Plotly figure
    """

    x = df[rt_col]
    y = df[porosity_col]

    fig = go.Figure()

    from modules.crossplot.crossplot_helpers import prepare_crossplot_df

    df_plot = prepare_crossplot_df(
        df,
        rt_col,
        porosity_col,
        color_by
    )

    df_plot["__X__"] = df_plot[rt_col]
    df_plot["__Y__"] = df_plot[porosity_col]

    customdata, hovertemplate, hover_cols = build_crossplot_hover(df_plot, config)

    # -------------------------------
    # Data points with optional coloring
    # -------------------------------
    if color_by and color_by in df.columns:
        colors = df_plot[color_by]
        marker_dict = dict(
            color=colors,
            colorscale=colormap,
            showscale=True,
            size=6,
            opacity=0.7,
            colorbar=dict(title=color_by)
        )
    else:
        marker_dict = dict(color='blue', size=6, opacity=0.7)

    fig.add_trace(
        go.Scatter(
            x=df_plot[rt_col],
            y=df_plot[porosity_col],
            mode='markers',
            name='Data',
            marker=marker_dict,
            customdata=customdata,
            hovertemplate=hovertemplate
        )
    )
    fig.update_layout(meta=dict(hover_cols=hover_cols))

    # -------------------------------
    # Water saturation lines
    # -------------------------------
    rt_vals = np.logspace(np.log10(x.min()), np.log10(x.max()), 200) if x_scale=="log" else np.linspace(x.min(), x.max(), 200)

    for sw in sw_lines:
        # phi = (Sw * (Rt / Rw)^(1/n))^(1/m)
        phi_line = (sw * (rt_vals / rw) ** (1/n)) ** (1/m)
        fig.add_trace(
            go.Scatter(
                x=rt_vals,
                y=phi_line,
                mode='lines',
                name=f"Sw = {sw:.2f}",
                line=dict(dash='dash', width=2)
            )
        )

    # -------------------------------
    # Layout
    # -------------------------------
    fig.update_xaxes(
        title=f"Resistivity ({rt_col}) [ohm·m]",
        type=x_scale,
        showgrid=show_grid,
        range=np.log10(x_range) if (x_range and x_scale=="log") else x_range
    )
    fig.update_yaxes(
        title=f"Porosity ({porosity_col}) [fraction]",
        type=y_scale,
        showgrid=show_grid,
        range=np.log10(y_range) if (y_range and y_scale=="log") else y_range
    )
    fig.update_layout(
        title=title,
        template="plotly_white",
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
        width=700,
        height=600,
        margin=dict(l=50, r=50, t=50, b=50)
    )

    return fig
