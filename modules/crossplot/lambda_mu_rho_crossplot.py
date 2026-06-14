from modules.crossplot.crossplot_helpers import prepare_crossplot_df
import numpy as np
import plotly.graph_objects as go

from modules.crossplot.hover_function import build_crossplot_hover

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


def lambda_mu_rho_crossplot(
    df,
    config,
    mu_rho_col="MU_RHO",
    lambda_rho_col="LAMBDA_RHO",
    color_by=None,
    colormap="Viridis",
    title="LambdaRho vs MuRho",
    x_range=None,
    y_range=None,
    show_grid=True
):
    """
    Crossplot LambdaRho vs MuRho

    Requires curves already available in dataframe:
        MU_RHO
        LAMBDA_RHO
    """

    df = df.copy()

    x = _get_curve(df, mu_rho_col)
    y = _get_curve(df, lambda_rho_col)

    if x is None or y is None:
        raise ValueError(
            f"Missing curves. Required: {mu_rho_col}, {lambda_rho_col}"
        )

    fig = go.Figure()

    df_plot = df.copy()

    df_plot = prepare_crossplot_df(
        df,
        mu_rho_col,
        lambda_rho_col,
        color_by
    )

    df_plot["__X__"] = df_plot[mu_rho_col]
    df_plot["__Y__"] = df_plot[lambda_rho_col]

    customdata, hovertemplate, hover_cols = build_crossplot_hover(df_plot,config)

    # color logic
    if color_by and color_by in df.columns:
        marker_dict = dict(
            color=df_plot[color_by],
            colorscale=colormap,
            showscale=True,
            size=6,
            opacity=0.75,
            colorbar=dict(title=color_by)
        )
    else:
        marker_dict = dict(
            size=6,
            opacity=0.75
        )

    fig.add_trace(
        go.Scatter(
            x=df_plot[mu_rho_col],
            y=df_plot[lambda_rho_col],
            mode="markers",
            marker=marker_dict,
            name="Data",
            customdata=customdata,
            hovertemplate=hovertemplate
        )
    )
    fig.update_layout(meta=dict(hover_cols=hover_cols))
    fig.update_xaxes(
        title=mu_rho_col,
        showgrid=show_grid,
        range=x_range
    )

    fig.update_yaxes(
        title=lambda_rho_col,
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