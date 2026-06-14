from modules.crossplot.crossplot_helpers import prepare_crossplot_df
import numpy as np
import plotly.graph_objects as go
from .hover_function import build_crossplot_hover

def _get_curve(df, col_name):
    """
    Safely get curve from dataframe.
    Returns None if curve not available.
    """
    if col_name is None:
        return None
        
    if col_name not in df.columns:
        return None
        
    return df[col_name]

import plotly.graph_objects as go


def ai_vpvs_crossplot(
    df,
    config,
    ai_col="AI",
    vpvs_col="VPVS",
    color_by=None,
    colormap="Viridis",
    title="AI vs Vp/Vs Crossplot",
    x_range=None,
    y_range=None,
    show_grid=True
):
    """
    Crossplot AI vs VPVS

    Requires curves already available in dataframe:
        AI
        VPVS
    """

    df = df.copy()

    x = _get_curve(df, vpvs_col)
    y = _get_curve(df, ai_col)

    if x is None or y is None:
        raise ValueError(
            f"Missing curves. Required: {ai_col}, {vpvs_col}"
        )

    fig = go.Figure()

    df_plot = df.copy()

    # tambahin DEPTH kalau ada
    df_plot = prepare_crossplot_df(
        df,
        vpvs_col,
        ai_col,
        color_by
    )

    df_plot["__X__"] = df_plot[vpvs_col]
    df_plot["__Y__"] = df_plot[ai_col]

    customdata, hovertemplate, hover_cols = build_crossplot_hover(df_plot, config)

    # color logic
    if color_by and color_by in df.columns:
        marker_dict = dict(
            color=df_plot[color_by],
            colorscale=colormap,
            showscale=True,
            size=6,
            opacity=0.7,
            colorbar=dict(title=color_by)
        )
    else:
        marker_dict = dict(
            size=6,
            opacity=0.7
        )

    fig.add_trace(
        go.Scatter(
            x=df_plot[vpvs_col],
            y=df_plot[ai_col],
            mode="markers",
            marker=marker_dict,
            name="Data",
            customdata=customdata,
            hovertemplate=hovertemplate
        )
    )

    fig.update_layout(meta=dict(hover_cols=hover_cols))
    fig.update_xaxes(
        title=vpvs_col,
        showgrid=show_grid,
        range=x_range
    )

    fig.update_yaxes(
        title=ai_col,
        showgrid=show_grid,
        range=y_range
    )

    fig.update_layout(
        template="plotly_white",
        title=title,
        height=650,
        margin=dict(l=40, r=40, t=60, b=40)
    )

    return fig